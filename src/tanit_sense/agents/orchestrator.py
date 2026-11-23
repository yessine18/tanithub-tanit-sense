"""Hybrid BI/platform evidence orchestrator with bounded LLM explanation."""

from __future__ import annotations

import math
from typing import Any, Literal, TypedDict
from uuid import UUID, uuid4

from langgraph.graph import END, StateGraph

from tanit_sense.agents.dgx_client import DGXInferenceClient
from tanit_sense.agents.prompt_templates import (
    NarrativeOutput,
    build_deterministic_template_narrative,
    sanitize_untrusted_text,
)
from tanit_sense.agents.tools import (
    ForecastState,
    HybridForecastEvidence,
    PolicyGateResult,
    RestockCardPayload,
    StoreCandidateContext,
)
from tanit_sense.core.config import settings
from tanit_sense.domain.replenishment import (
    ReplenishmentDecision,
    ReplenishmentInput,
    ReplenishmentSolver,
)


class OrchestratorState(TypedDict, total=False):
    candidate: StoreCandidateContext
    recommendation_id: UUID
    min_confidence_threshold: float
    forecast: HybridForecastEvidence
    replenishment: ReplenishmentDecision
    policy_gate: PolicyGateResult
    terminal_status: str
    narrative: NarrativeOutput
    used_dgx_llm: bool
    card: RestockCardPayload


def _zero_decision(candidate: StoreCandidateContext, reason: str) -> ReplenishmentDecision:
    effective = ReplenishmentSolver.calculate_effective_inventory(
        candidate.current_on_hand,
        candidate.in_transit_units,
        candidate.committed_units,
    )
    return ReplenishmentDecision(
        effective_inventory=effective,
        safety_stock=0,
        reorder_point=0,
        raw_deficit=0,
        is_restock_needed=False,
        recommended_quantity=0,
        carton_count=0,
        unlocked_price_tier="NONE",
        effective_unit_cost=candidate.wholesale_price_tnd,
        total_landed_procurement_cost=0.0,
        projected_net_margin_tnd=0.0,
        reason_code=reason,
    )


def _facts(state: OrchestratorState) -> dict[str, object]:
    candidate = state["candidate"]
    forecast = state["forecast"]
    replenishment = state["replenishment"]
    return {
        "sku_bcu": sanitize_untrusted_text(candidate.sku_bcu, max_len=64),
        "product_title": sanitize_untrusted_text(candidate.product_title, max_len=80),
        "forecast_state": forecast.state.value,
        "bi_baseline_p50_units": forecast.bi_baseline_p50_units,
        "platform_adjustment_units": forecast.platform_adjustment_units,
        "final_p50_units": forecast.final_p50_units,
        "final_p90_units": forecast.final_p90_units,
        "confidence_score": forecast.confidence_score,
        "drivers": [driver.model_dump() for driver in forecast.drivers],
        "limitations": forecast.limitations,
        "effective_inventory": replenishment.effective_inventory,
        "reorder_point": replenishment.reorder_point,
        "recommended_quantity": replenishment.recommended_quantity,
        "carton_count": replenishment.carton_count,
        "unlocked_price_tier": replenishment.unlocked_price_tier,
    }


class RestockOrchestrator:
    """Prepare an explainable proposed cart line; never submit a purchase order."""

    def __init__(
        self,
        *,
        dgx_client: DGXInferenceClient | None = None,
        min_confidence_threshold: float | None = None,
    ) -> None:
        self._dgx_client = dgx_client or DGXInferenceClient()
        self._min_confidence = (
            min_confidence_threshold
            if min_confidence_threshold is not None
            else settings.MIN_RESTOCK_CONFIDENCE_THRESHOLD
        )
        self._graph = self._compile_graph()

    @staticmethod
    def _node_contract_check(state: OrchestratorState) -> dict[str, Any]:
        candidate = state["candidate"]
        bi = candidate.bi_forecast
        limitations = list(candidate.limitations)

        if candidate.evidence_conflict:
            forecast_state = ForecastState.CONFLICTING_EVIDENCE
        elif bi is not None and candidate.current_date > bi.valid_until:
            forecast_state = ForecastState.STALE
            limitations.append("BI result is past its declared validity window")
        elif bi is None and candidate.platform_forecast_p50_units is None:
            forecast_state = ForecastState.INSUFFICIENT_EVIDENCE
            limitations.append("No BI result or approved platform forecast is available")
        elif bi is None or bi.cold_start:
            forecast_state = ForecastState.COLD_START
        else:
            forecast_state = ForecastState.READY

        if bi is not None and bi.data_cutoff > candidate.current_date:
            raise ValueError("BI result data_cutoff cannot be in the future")

        horizon = bi.horizon_days if bi is not None else 7
        baseline_p50 = bi.p50_units if bi is not None else None
        baseline_p90 = bi.p90_units if bi is not None else None
        if bi is None and candidate.platform_forecast_p50_units is not None:
            final_p50 = candidate.platform_forecast_p50_units
            final_p90 = candidate.platform_forecast_p90_units or final_p50
            adjustment = final_p50
        elif bi is not None:
            adjustment = candidate.platform_adjustment_units
            final_p50 = max(0.0, bi.p50_units + adjustment)
            final_p90 = max(final_p50, bi.p90_units + adjustment)
        else:
            adjustment = 0.0
            final_p50 = final_p90 = 0.0

        confidence_values = [
            value
            for value in (
                bi.confidence_score if bi is not None else None,
                candidate.platform_confidence_score,
            )
            if value is not None
        ]
        confidence = min(confidence_values) if confidence_values else 0.0
        return {
            "forecast": HybridForecastEvidence(
                tenant_id=candidate.tenant_id,
                store_id=candidate.store_id,
                sku_bcu=candidate.sku_bcu,
                state=forecast_state,
                horizon_days=horizon,
                bi_baseline_p50_units=baseline_p50,
                bi_baseline_p90_units=baseline_p90,
                platform_adjustment_units=adjustment,
                final_p50_units=final_p50,
                final_p90_units=final_p90,
                confidence_score=confidence,
                bi_model_version=bi.model_version if bi is not None else None,
                platform_model_version=candidate.platform_model_version,
                data_cutoff=bi.data_cutoff if bi is not None else candidate.current_date,
                drivers=candidate.drivers,
                source_versions={
                    key: value
                    for key, value in {
                        "bi_model": bi.model_version if bi is not None else None,
                        "platform_model": candidate.platform_model_version,
                    }.items()
                    if value is not None
                },
                limitations=limitations,
            )
        }

    @staticmethod
    def _node_constraint_solver(state: OrchestratorState) -> dict[str, Any]:
        candidate = state["candidate"]
        forecast = state["forecast"]
        blocked_states = {
            ForecastState.STALE,
            ForecastState.CONFLICTING_EVIDENCE,
            ForecastState.INSUFFICIENT_EVIDENCE,
        }
        if forecast.state in blocked_states or forecast.final_p50_units <= 0:
            return {"replenishment": _zero_decision(candidate, forecast.state.value)}

        horizon = max(1, forecast.horizon_days)
        mean_daily = forecast.final_p50_units / horizon
        total_std = max(0.0, forecast.final_p90_units - forecast.final_p50_units) / 1.28155
        std_daily = total_std / math.sqrt(horizon)
        decision = ReplenishmentSolver.optimize_order_quantity(
            ReplenishmentInput(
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
        )
        return {"replenishment": decision}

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

        blocked_states = {
            ForecastState.STALE,
            ForecastState.CONFLICTING_EVIDENCE,
            ForecastState.INSUFFICIENT_EVIDENCE,
        }
        if forecast.state in blocked_states:
            status = forecast.state.value
            reason = "Forecast evidence requires review before a cart can be prepared"
        elif not replenishment.is_restock_needed:
            status = "STOCK_SUFFICIENT"
            reason = "Effective inventory meets the deterministic reorder point"
        elif not meets_confidence:
            status = "ABSTAINED_LOW_CONFIDENCE"
            reason = "Forecast confidence is below the configured threshold"
        elif not within_budget:
            status = "ABSTAINED_BUDGET_CAP"
            reason = "Proposed landed cost exceeds the remaining manager budget"
        else:
            return {
                "policy_gate": PolicyGateResult(
                    approved_for_card=True,
                    reason="Evidence and constraints passed; manager review is required",
                    within_budget=True,
                    meets_confidence=True,
                ),
                "terminal_status": "PENDING_APPROVAL",
            }

        narrative = build_deterministic_template_narrative(_facts(state))
        narrative = narrative.model_copy(update={"risk_note": reason})
        card = self._build_card(state, status, narrative, used_llm=False)
        return {
            "policy_gate": PolicyGateResult(
                approved_for_card=False,
                reason=reason,
                within_budget=within_budget,
                meets_confidence=meets_confidence,
            ),
            "terminal_status": status,
            "narrative": narrative,
            "used_dgx_llm": False,
            "card": card,
        }

    @staticmethod
    def _route_policy_gate(state: OrchestratorState) -> Literal["pass", "abstain"]:
        return "pass" if state["policy_gate"].approved_for_card else "abstain"

    async def _node_context_reasoning(self, state: OrchestratorState) -> dict[str, Any]:
        narrative, used_llm = await self._dgx_client.generate_narrative(_facts(state))
        return {"narrative": narrative, "used_dgx_llm": used_llm}

    @staticmethod
    def _build_card(
        state: OrchestratorState,
        status: str,
        narrative: NarrativeOutput,
        *,
        used_llm: bool,
    ) -> RestockCardPayload:
        candidate = state["candidate"]
        return RestockCardPayload(
            recommendation_id=state["recommendation_id"],
            tenant_id=candidate.tenant_id,
            store_id=candidate.store_id,
            sku_bcu=sanitize_untrusted_text(candidate.sku_bcu, max_len=64),
            product_title=sanitize_untrusted_text(candidate.product_title, max_len=80),
            batch_date=candidate.current_date,
            status=status,
            forecast=state["forecast"],
            replenishment=state["replenishment"],
            narrative=narrative,
            used_dgx_llm=used_llm,
        )

    def _node_cart_prepare(self, state: OrchestratorState) -> dict[str, Any]:
        return {
            "card": self._build_card(
                state,
                "PENDING_APPROVAL",
                state["narrative"],
                used_llm=state.get("used_dgx_llm", False),
            )
        }

    def _compile_graph(self) -> Any:
        builder: StateGraph[OrchestratorState] = StateGraph(OrchestratorState)
        builder.add_node("node_contract_check", self._node_contract_check)
        builder.add_node("node_constraint_solver", self._node_constraint_solver)
        builder.add_node("node_policy_gate", self._node_policy_gate)
        builder.add_node("node_context_reasoning", self._node_context_reasoning)
        builder.add_node("node_cart_prepare", self._node_cart_prepare)
        builder.set_entry_point("node_contract_check")
        builder.add_edge("node_contract_check", "node_constraint_solver")
        builder.add_edge("node_constraint_solver", "node_policy_gate")
        builder.add_conditional_edges(
            "node_policy_gate",
            self._route_policy_gate,
            {"pass": "node_context_reasoning", "abstain": END},
        )
        builder.add_edge("node_context_reasoning", "node_cart_prepare")
        builder.add_edge("node_cart_prepare", END)
        return builder.compile()

    async def run(
        self,
        candidate: StoreCandidateContext,
        *,
        recommendation_id: UUID | None = None,
        min_confidence_threshold: float | None = None,
    ) -> RestockCardPayload:
        initial: OrchestratorState = {
            "candidate": candidate,
            "recommendation_id": recommendation_id or uuid4(),
            "min_confidence_threshold": (
                self._min_confidence
                if min_confidence_threshold is None
                else min_confidence_threshold
            ),
        }
        final_state: OrchestratorState = await self._graph.ainvoke(initial)
        return final_state["card"]
