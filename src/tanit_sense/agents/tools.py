"""Typed Pydantic contracts for LangGraph state nodes and agentic tool boundaries."""

from __future__ import annotations

from datetime import date
from uuid import UUID

from pydantic import AliasChoices, BaseModel, Field

from tanit_sense.agents.prompt_templates import NarrativeOutput
from tanit_sense.domain.replenishment import ReplenishmentDecision
from tanit_sense.domain.taxonomy import DemandCategory
from tanit_sense.forecasting.features import ExternalFeaturePoint


class StoreCandidateContext(BaseModel):
    """Input state payload specifying one tenant store-SKU evaluation request."""

    tenant_id: UUID
    store_id: UUID
    sku_bcu: str = Field(min_length=1, max_length=64)
    product_title: str = ""
    dates: list[date]
    observed_sales: list[float]
    on_hand_history: list[int]
    store_open_flags: list[bool] | None = None
    latest_data_date: date
    current_date: date
    current_on_hand: int = Field(ge=0)
    in_transit_units: int = Field(default=0, ge=0)
    committed_units: int = Field(default=0, ge=0)
    mean_lead_time_days: float = Field(gt=0.0)
    std_lead_time_days: float = Field(default=0.0, ge=0.0)
    carton_pack_qty: int = Field(default=1, ge=1)
    min_order_qty: int = Field(default=1, ge=1)
    unit_retail_price_tnd: float = Field(gt=0.0)
    wholesale_price_tnd: float = Field(
        gt=0.0,
        validation_alias=AliasChoices("wholesale_price_tnd", "c1_wholesale_price_tnd"),
        description="Base wholesale unit price in TND",
    )
    tiered_prices: dict[int, float] | None = None

    @property
    def c1_wholesale_price_tnd(self) -> float:
        return self.wholesale_price_tnd

    monthly_budget_remaining_tnd: float | None = Field(default=None, ge=0.0)
    cod_return_rate: float = Field(default=0.0, ge=0.0, lt=1.0)
    external_signals: dict[date, ExternalFeaturePoint] | None = None


class PolicyGateResult(BaseModel):
    """Deterministic pre-dispatch policy gate outcome."""

    approved_for_card: bool
    reason: str
    within_budget: bool
    meets_confidence: bool


class RestockCardPayload(BaseModel):
    """Explainable HITL restock recommendation awaiting manager validation (INV-02)."""

    recommendation_id: UUID
    tenant_id: UUID
    store_id: UUID
    sku_bcu: str
    product_title: str
    batch_date: date
    status: (
        str  # PENDING_APPROVAL | ABSTAINED_LOW_CONFIDENCE | ABSTAINED_BUDGET_CAP | STOCK_SUFFICIENT
    )
    demand_category: DemandCategory
    forecast_7d_p50: float = Field(ge=0.0)
    forecast_7d_p90: float = Field(ge=0.0)
    confidence_score: float = Field(ge=0.0, le=1.0)
    replenishment: ReplenishmentDecision
    narrative: NarrativeOutput
    used_dgx_llm: bool = False
