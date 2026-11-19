"""Typed contracts for hybrid forecasting, XAI evidence, and approval cards."""

from __future__ import annotations

from datetime import date, datetime
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, Field, model_validator

from tanit_sense.agents.prompt_templates import NarrativeOutput
from tanit_sense.domain.replenishment import ReplenishmentDecision


class ForecastState(StrEnum):
    """Visible evidence states; none may be silently converted into a forecast."""

    READY = "READY"
    COLD_START = "COLD_START"
    STALE = "STALE"
    CONFLICTING_EVIDENCE = "CONFLICTING_EVIDENCE"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"


class ForecastDriver(BaseModel):
    """Pre-computed local attribution supplied to the LLM as read-only evidence."""

    feature: str = Field(min_length=1, max_length=120)
    contribution_units: float
    evidence_ref: str = Field(min_length=1, max_length=240)


class BIForecastResult(BaseModel):
    """Governed quantitative result received from the BI forecasting service."""

    tenant_id: UUID
    store_id: UUID
    sku_bcu: str = Field(min_length=1, max_length=64)
    horizon_days: int = Field(ge=1, le=365)
    generated_at: datetime
    data_cutoff: date
    valid_until: date
    model_version: str = Field(min_length=1, max_length=120)
    p50_units: float = Field(ge=0.0)
    p90_units: float = Field(ge=0.0)
    confidence_score: float = Field(ge=0.0, le=1.0)
    unit: str = Field(default="units", pattern="^units$")
    cold_start: bool = False
    feature_families: set[str] = Field(default_factory=set)

    @model_validator(mode="after")
    def validate_quantiles_and_provenance(self) -> BIForecastResult:
        if self.p90_units < self.p50_units:
            raise ValueError("p90_units must be greater than or equal to p50_units")
        if self.valid_until < self.data_cutoff:
            raise ValueError("valid_until cannot precede data_cutoff")
        return self


class StoreCandidateContext(BaseModel):
    """One tenant-scoped store/SKU evaluation without direct ERP or POS inputs."""

    tenant_id: UUID
    store_id: UUID
    sku_bcu: str = Field(min_length=1, max_length=64)
    product_title: str = ""
    current_date: date
    bi_forecast: BIForecastResult | None = None
    platform_forecast_p50_units: float | None = Field(default=None, ge=0.0)
    platform_forecast_p90_units: float | None = Field(default=None, ge=0.0)
    platform_adjustment_units: float = 0.0
    platform_model_version: str | None = Field(default=None, max_length=120)
    platform_confidence_score: float | None = Field(default=None, ge=0.0, le=1.0)
    evidence_conflict: bool = False
    drivers: list[ForecastDriver] = Field(default_factory=list, max_length=20)
    limitations: list[str] = Field(default_factory=list, max_length=10)
    current_on_hand: int = Field(ge=0)
    in_transit_units: int = Field(default=0, ge=0)
    committed_units: int = Field(default=0, ge=0)
    mean_lead_time_days: float = Field(gt=0.0)
    std_lead_time_days: float = Field(default=0.0, ge=0.0)
    carton_pack_qty: int = Field(default=1, ge=1)
    min_order_qty: int = Field(default=1, ge=1)
    unit_retail_price_tnd: float = Field(gt=0.0)
    wholesale_price_tnd: float = Field(gt=0.0)
    tiered_prices: dict[int, float] | None = None
    monthly_budget_remaining_tnd: float | None = Field(default=None, ge=0.0)

    @model_validator(mode="after")
    def validate_scope_and_platform_quantiles(self) -> StoreCandidateContext:
        if self.bi_forecast is not None:
            bi = self.bi_forecast
            if (bi.tenant_id, bi.store_id, bi.sku_bcu) != (
                self.tenant_id,
                self.store_id,
                self.sku_bcu,
            ):
                raise ValueError("BI result scope does not match candidate tenant/store/SKU")
        p50 = self.platform_forecast_p50_units
        p90 = self.platform_forecast_p90_units
        if (p50 is None) != (p90 is None):
            raise ValueError("platform p50 and p90 must be supplied together")
        if p50 is not None and p90 is not None and p90 < p50:
            raise ValueError("platform p90 must be greater than or equal to platform p50")
        return self


class HybridForecastEvidence(BaseModel):
    """Auditable decomposition of BI baseline, platform adjustment, and final result."""

    state: ForecastState
    horizon_days: int = Field(ge=1)
    bi_baseline_p50_units: float | None = Field(default=None, ge=0.0)
    bi_baseline_p90_units: float | None = Field(default=None, ge=0.0)
    platform_adjustment_units: float
    final_p50_units: float = Field(ge=0.0)
    final_p90_units: float = Field(ge=0.0)
    confidence_score: float = Field(ge=0.0, le=1.0)
    bi_model_version: str | None = None
    platform_model_version: str | None = None
    drivers: list[ForecastDriver] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)


class PolicyGateResult(BaseModel):
    approved_for_card: bool
    reason: str
    within_budget: bool
    meets_confidence: bool


class RestockCardPayload(BaseModel):
    """Explainable proposed cart line; it never represents purchasing approval."""

    recommendation_id: UUID
    tenant_id: UUID
    store_id: UUID
    sku_bcu: str
    product_title: str
    batch_date: date
    status: str
    forecast: HybridForecastEvidence
    replenishment: ReplenishmentDecision
    narrative: NarrativeOutput
    used_dgx_llm: bool = False
