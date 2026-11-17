"""LangGraph closed-loop restock recommendation orchestrator (INV-01, INV-02, INV-07)."""

from __future__ import annotations

from datetime import date
from typing import Any, Literal, TypedDict
from uuid import UUID, uuid4

import numpy as np
from langgraph.graph import END, StateGraph

from tanit_sense.agents.dgx_client import DGXInferenceClient
from tanit_sense.agents.prompt_templates import (
    NarrativeOutput,
    build_deterministic_template_narrative,
    sanitize_untrusted_text,
)
from tanit_sense.agents.tools import PolicyGateResult, RestockCardPayload, StoreCandidateContext
from tanit_sense.core.config import settings
from tanit_sense.domain.replenishment import (
    ReplenishmentDecision,
    ReplenishmentInput,
    ReplenishmentSolver,
)
from tanit_sense.domain.taxonomy import DemandCategory, SyntetosBoylanClassifier
from tanit_sense.forecasting.baseline import ForecastDistribution
from tanit_sense.forecasting.ensemble import DemandForecaster
from tanit_sense.ingestion.decensoring import StockoutDecensor
from tanit_sense.ingestion.validator import IngestionValidator


class OrchestratorState(TypedDict, total=False):
    """Typed LangGraph state container for single store-SKU evaluation."""

    candidate: StoreCandidateContext
    recommendation_id: UUID
    use_prophet: bool
    min_confidence_threshold: float
    decensored_demand: list[float]
    demand_category: DemandCategory
    effective_inventory: int
    forecast: ForecastDistribution
    replenishment: ReplenishmentDecision
    policy_gate: PolicyGateResult
    terminal_status: str
    narrative: NarrativeOutput
    used_dgx_llm: bool
    card: RestockCardPayload


def _build_zero_demand_decision(eff_inv: int) -> ReplenishmentDecision:
    return ReplenishmentDecision(
        effective_inventory=eff_inv,
        safety_stock=0,
        reorder_point=0,
        raw_deficit=0,
        is_restock_needed=False,
        recommended_quantity=0,
        carton_count=0,
        unlocked_price_tier="NONE",
        effective_unit_cost=0.0,
        total_landed_procurement_cost=0.0,
        projected_net_margin_tnd=0.0,
        reason_code="ZERO_FORECAST_DEMAND",
    )


def _build_facts_dict(
    *,
    candidate: StoreCandidateContext,
    forecast: ForecastDistribution,
    replenishment: ReplenishmentDecision,
) -> dict[str, object]:
    return {
        "sku_bcu": sanitize_untrusted_text(candidate.sku_bcu, max_len=64),
        "product_title": sanitize_untrusted_text(candidate.product_title, max_len=80),
        "demand_category": forecast.demand_category.value,
        "model_name": forecast.model_name,
        "forecast_7d_p50": round(forecast.total_p50, 2),
        "forecast_7d_p90": round(forecast.total_p90, 2),
        "confidence_score": round(forecast.confidence_score, 4),
        "effective_inventory": replenishment.effective_inventory,
        "safety_stock": replenishment.safety_stock,
        "reorder_point": replenishment.reorder_point,
        "recommended_quantity": replenishment.recommended_quantity,
        "carton_count": replenishment.carton_count,
        "unlocked_price_tier": replenishment.unlocked_price_tier,
        "total_landed_procurement_cost": replenishment.total_landed_procurement_cost,
        "reason_code": replenishment.reason_code,
    }


class RestockOrchestrator:
    """Compiles and runs the 6-node LangGraph replenishment pipeline without ever executing POs."""

    def __init__(
        self,
        *,
        dgx_client: DGXInferenceClient | None = None,
        use_prophet: bool = True,
        min_confidence_threshold: float | None = None,
    ) -> None:
        self._dgx_client = dgx_client or DGXInferenceClient()
        self._use_prophet = use_prophet
        self._min_confidence = (
            min_confidence_threshold
            if min_confidence_threshold is not None
            else settings.MIN_RESTOCK_CONFIDENCE_THRESHOLD
        )
        self._graph = self._compile_graph()

    def _node_ingest_check(self, state: OrchestratorState) -> dict[str, Any]:
        candidate = state["candidate"]
        IngestionValidator.verify_data_freshness(
            latest_date=candidate.latest_data_date,
            current_date=candidate.current_date,
        )
        if not candidate.dates or not (
            len(candidate.dates) == len(candidate.observed_sales) == len(candidate.on_hand_history)
        ):
            raise ValueError(
                "dates, observed_sales, and on_hand_history must be non-empty with equal length"
            )
        decensored = StockoutDecensor.decensor_demand_series(
            observed_sales=candidate.observed_sales,
            on_hand_inventory=candidate.on_hand_history,
            store_open_flags=candidate.store_open_flags,
        )
        return {"decensored_demand": decensored}

    def _node_product_selection(self, state: OrchestratorState) -> dict[str, Any]:
        candidate = state["candidate"]
        decensored = state["decensored_demand"]
        category = SyntetosBoylanClassifier.classify(decensored)
        eff_inv = ReplenishmentSolver.calculate_effective_inventory(
            on_hand=candidate.current_on_hand,
            in_transit=candidate.in_transit_units,
            committed=candidate.committed_units,
        )
        return {
            "demand_category": category,
            "effective_inventory": eff_inv,
        }

    def _node_forecast_solver(self, state: OrchestratorState) -> dict[str, Any]:
        candidate = state["candidate"]
        decensored = state["decensored_demand"]
        eff_inv = state["effective_inventory"]
        use_prophet = state.get("use_prophet", self._use_prophet)

        forecast = DemandForecaster.forecast(
            dates=candidate.dates,
            demand_series=decensored,
            horizon_days=7,
            external_signals=candidate.external_signals,
            cod_return_rate=candidate.cod_return_rate,
            use_prophet=use_prophet,
        )

        mean_daily = forecast.total_p50 / max(1, forecast.horizon_days)
        if mean_daily <= 0.0:
            decision = _build_zero_demand_decision(eff_inv)
            return {"forecast": forecast, "replenishment": decision}

        recent_window = decensored[-min(28, len(decensored)) :]
        std_daily = float(np.std(recent_window)) if len(recent_window) > 1 else 0.0
        inp = ReplenishmentInput(
            on_hand_units=candidate.current_on_hand,
            in_transit_units=candidate.in_transit_units,
            committed_units=candidate.committed_units,
            mean_daily_demand=mean_daily,
            std_daily_demand=std_daily,
            mean_lead_time_days=candidate.mean_lead_time_days,
            std_lead_time_days=candidate.std_lead_time_days,
            service_level_z=settings.DEFAULT_SERVICE_LEVEL_Z,
            carton_pack_qty=candidate.carton_pack_qty,
            min_order_qty=candidate.min_order_qty,
            unit_retail_price=candidate.unit_retail_price_tnd,
            base_wholesale_price=candidate.wholesale_price_tnd,
            tiered_prices=candidate.tiered_prices,
        )
        decision = ReplenishmentSolver.optimize_order_quantity(inp)
        return {"forecast": forecast, "replenishment": decision}

    def _node_policy_gate(self, state: OrchestratorState) -> dict[str, Any]:
        candidate = state["candidate"]
        forecast = state["forecast"]
        replenishment = state["replenishment"]
        threshold = state.get("min_confidence_threshold", self._min_confidence)

        meets_confidence = forecast.confidence_score >= threshold
        within_budget = (
            candidate.monthly_budget_remaining_tnd is None
            or replenishment.total_landed_procurement_cost <= candidate.monthly_budget_remaining_tnd
        )

        if not replenishment.is_restock_needed or replenishment.recommended_quantity == 0:
            gate = PolicyGateResult(
                approved_for_card=False,
                reason="Effective inventory meets or exceeds reorder point",
                within_budget=True,
                meets_confidence=meets_confidence,
            )
            status = "STOCK_SUFFICIENT"
        elif not meets_confidence:
            gate = PolicyGateResult(
                approved_for_card=False,
                reason=(
                    f"Forecast confidence {forecast.confidence_score:.2f} "
                    f"below threshold {threshold:.2f}"
                ),
                within_budget=within_budget,
                meets_confidence=False,
            )
            status = "ABSTAINED_LOW_CONFIDENCE"
        elif not within_budget:
            gate = PolicyGateResult(
                approved_for_card=False,
                reason=(
                    f"Order cost {replenishment.total_landed_procurement_cost:.2f} TND "
                    f"exceeds remaining budget {candidate.monthly_budget_remaining_tnd:.2f} TND"
                ),
                within_budget=False,
                meets_confidence=True,
            )
            status = "ABSTAINED_BUDGET_CAP"
        else:
            gate = PolicyGateResult(
                approved_for_card=True,
                reason="Passed confidence and budget gates; staging HITL approval card",
                within_budget=True,
                meets_confidence=True,
            )
            return {"policy_gate": gate, "terminal_status": "PENDING_APPROVAL"}

        # Abstention/sufficient path short-circuits DGX LLM and builds deterministic card.
        facts = _build_facts_dict(
            candidate=candidate,
            forecast=forecast,
            replenishment=replenishment,
        )
        narrative = build_deterministic_template_narrative(facts)
        narrative = narrative.model_copy(update={"risk_note": gate.reason[:250]})
        card = RestockCardPayload(
            recommendation_id=state["recommendation_id"],
            tenant_id=candidate.tenant_id,
            store_id=candidate.store_id,
            sku_bcu=sanitize_untrusted_text(candidate.sku_bcu, max_len=64),
            product_title=sanitize_untrusted_text(candidate.product_title, max_len=80),
            batch_date=candidate.current_date,
            status=status,
            demand_category=forecast.demand_category,
            forecast_7d_p50=forecast.total_p50,
            forecast_7d_p90=forecast.total_p90,
            confidence_score=forecast.confidence_score,
            replenishment=replenishment,
            narrative=narrative,
            used_dgx_llm=False,
        )
        return {
            "policy_gate": gate,
            "terminal_status": status,
            "narrative": narrative,
            "used_dgx_llm": False,
            "card": card,
        }

    @staticmethod
    def _route_policy_gate(state: OrchestratorState) -> Literal["pass", "abstain"]:
        return "pass" if state["policy_gate"].approved_for_card else "abstain"

    async def _node_context_reasoning(self, state: OrchestratorState) -> dict[str, Any]:
        facts = _build_facts_dict(
            candidate=state["candidate"],
            forecast=state["forecast"],
            replenishment=state["replenishment"],
        )
        narrative, used_llm = await self._dgx_client.generate_narrative(facts)
        return {"narrative": narrative, "used_dgx_llm": used_llm}

    def _node_emit_restock_card(self, state: OrchestratorState) -> dict[str, Any]:
        candidate = state["candidate"]
        forecast = state["forecast"]
        replenishment = state["replenishment"]
        narrative = state["narrative"]
        batch_date: date = candidate.current_date
        card = RestockCardPayload(
            recommendation_id=state["recommendation_id"],
            tenant_id=candidate.tenant_id,
            store_id=candidate.store_id,
            sku_bcu=sanitize_untrusted_text(candidate.sku_bcu, max_len=64),
            product_title=sanitize_untrusted_text(candidate.product_title, max_len=80),
            batch_date=batch_date,
            status="PENDING_APPROVAL",
            demand_category=forecast.demand_category,
            forecast_7d_p50=forecast.total_p50,
            forecast_7d_p90=forecast.total_p90,
            confidence_score=forecast.confidence_score,
            replenishment=replenishment,
            narrative=narrative,
            used_dgx_llm=state.get("used_dgx_llm", False),
        )
        return {"card": card}

    def _compile_graph(self) -> Any:
        builder: StateGraph[OrchestratorState] = StateGraph(OrchestratorState)
        builder.add_node("node_ingest_check", self._node_ingest_check)
        builder.add_node("node_product_selection", self._node_product_selection)
        builder.add_node("node_forecast_solver", self._node_forecast_solver)
        builder.add_node("node_policy_gate", self._node_policy_gate)
        builder.add_node("node_context_reasoning", self._node_context_reasoning)
        builder.add_node("node_emit_restock_card", self._node_emit_restock_card)

        builder.set_entry_point("node_ingest_check")
        builder.add_edge("node_ingest_check", "node_product_selection")
        builder.add_edge("node_product_selection", "node_forecast_solver")
        builder.add_edge("node_forecast_solver", "node_policy_gate")
        builder.add_conditional_edges(
            "node_policy_gate",
            self._route_policy_gate,
            {"pass": "node_context_reasoning", "abstain": END},  # nosec B105
        )
        builder.add_edge("node_context_reasoning", "node_emit_restock_card")
        builder.add_edge("node_emit_restock_card", END)
        return builder.compile()

    async def run(
        self,
        candidate: StoreCandidateContext,
        *,
        recommendation_id: UUID | None = None,
        use_prophet: bool | None = None,
        min_confidence_threshold: float | None = None,
    ) -> RestockCardPayload:
        """Execute deterministic + explainable pipeline; never dispatches B2B POs (INV-02)."""
        initial: OrchestratorState = {
            "candidate": candidate,
            "recommendation_id": recommendation_id or uuid4(),
            "use_prophet": self._use_prophet if use_prophet is None else use_prophet,
            "min_confidence_threshold": (
                self._min_confidence
                if min_confidence_threshold is None
                else min_confidence_threshold
            ),
        }
        final_state: OrchestratorState = await self._graph.ainvoke(initial)
        return final_state["card"]
