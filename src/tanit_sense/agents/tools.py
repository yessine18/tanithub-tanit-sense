"""Typed contracts for hybrid forecasting, XAI evidence, and approval cards."""

from __future__ import annotations

from datetime import UTC, date, datetime
from enum import StrEnum
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, field_validator, model_validator

from tanit_sense.agents.prompt_templates import NarrativeOutput
from tanit_sense.domain.contracts import AwareDateTime, VersionedContract
from tanit_sense.domain.replenishment import ReplenishmentDecision


class ForecastState(StrEnum):
    """Visible evidence states; none may be silently converted into a forecast."""

    READY = "READY"
    COLD_START = "COLD_START"
    STALE = "STALE"
    CONFLICTING_EVIDENCE = "CONFLICTING_EVIDENCE"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"


class ForecastGrain(StrEnum):
    STORE_SKU = "STORE_SKU"
    STORE_CATEGORY = "STORE_CATEGORY"


class EvidenceOverlapPolicy(StrEnum):
    """Declared treatment when a platform driver overlaps a BI feature family."""

    EXCLUDE_IF_BI_USED = "EXCLUDE_IF_BI_USED"
    RESIDUALIZED = "RESIDUALIZED"
    INDEPENDENT = "INDEPENDENT"


class ForecastDriver(VersionedContract):
    """Pre-computed local attribution supplied to the LLM as read-only evidence."""

    feature: str = Field(min_length=1, max_length=120)
    feature_family: str | None = Field(default=None, min_length=1, max_length=120)
    contribution_units: float
    evidence_ref: str = Field(min_length=1, max_length=240)
    overlap_policy: EvidenceOverlapPolicy = EvidenceOverlapPolicy.EXCLUDE_IF_BI_USED
    baseline_units: float | None = Field(default=None, ge=0.0)
    model_version: str | None = Field(default=None, max_length=120)
    unit: str = Field(default="units", pattern="^units$")


class MarketEvidenceFreshness(StrEnum):
    FUTURE = "FUTURE"
    ACTIVE = "ACTIVE"
    EXPIRED = "EXPIRED"


class MarketEvidenceContext(VersionedContract):
    """Read-only market metadata; it cannot create forecast units by itself."""

    evidence_id: UUID
    feature_family: str | None = Field(default=None, max_length=120)
    freshness_state: MarketEvidenceFreshness
    confidence_score: float = Field(ge=0.0, le=1.0)
    decay_factor: float = Field(ge=0.0, le=1.0)
    confidence_weighted_score: float = Field(ge=-1.0, le=1.0)
    source_version: str = Field(min_length=1, max_length=120)
    provenance_ref: str = Field(min_length=1, max_length=500)
    expires_at: AwareDateTime


class BIForecastResult(VersionedContract):
    """Governed quantitative result received from the BI forecasting service."""

    forecast_id: UUID = Field(default_factory=uuid4)
    tenant_id: UUID
    store_id: UUID
    grain: ForecastGrain = ForecastGrain.STORE_SKU
    sku_bcu: str | None = Field(default=None, min_length=1, max_length=64)
    category_id: str | None = Field(default=None, min_length=1, max_length=80)
    horizon_days: int = Field(ge=1, le=365)
    generated_at: AwareDateTime
    data_cutoff: date
    valid_until: date
    source_system: str = Field(default="BI_ZEN", min_length=1, max_length=80)
    model_version: str = Field(min_length=1, max_length=120)
    p50_units: float = Field(ge=0.0)
    p90_units: float = Field(ge=0.0)
    confidence_score: float = Field(ge=0.0, le=1.0)
    confidence_definition: str = Field(min_length=1, max_length=240)
    calibration_method: str | None = Field(default=None, max_length=120)
    unit: str = Field(default="units", pattern="^units$")
    cold_start: bool = False
    feature_families: set[str]

    @field_validator("feature_families", mode="before")
    @classmethod
    def parse_feature_families(cls, value: object) -> object:
        if isinstance(value, str):
            return {item.strip() for item in value.split(",") if item.strip()}
        return value

    @model_validator(mode="after")
    def validate_quantiles_and_provenance(self) -> BIForecastResult:
        if self.p90_units < self.p50_units:
            raise ValueError("p90_units must be greater than or equal to p50_units")
        if self.generated_at.date() < self.data_cutoff:
            raise ValueError("generated_at cannot precede data_cutoff")
        if self.valid_until < self.generated_at.date():
            raise ValueError("valid_until cannot precede generated_at")
        if self.grain == ForecastGrain.STORE_SKU:
            if self.sku_bcu is None or self.category_id is not None:
                raise ValueError("STORE_SKU forecasts require sku_bcu and no category_id")
        if self.grain == ForecastGrain.STORE_CATEGORY:
            if self.category_id is None or self.sku_bcu is not None:
                raise ValueError("STORE_CATEGORY forecasts require category_id and no sku_bcu")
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
    platform_horizon_days: int | None = Field(default=None, ge=1, le=365)
    platform_adjustment_units: float = 0.0
    platform_model_version: str | None = Field(default=None, max_length=120)
    platform_confidence_score: float | None = Field(default=None, ge=0.0, le=1.0)
    evidence_conflict: bool = False
    drivers: list[ForecastDriver] = Field(default_factory=list, max_length=20)
    limitations: list[str] = Field(default_factory=list, max_length=10)
    market_evidence: list[MarketEvidenceContext] = Field(default_factory=list, max_length=20)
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
    supplier_available_stock: int = Field(default=0, ge=0)
    supplier_valid_on: date | None = None
    storage_capacity_units: int | None = Field(default=None, ge=0)
    accepted_delivery_days: list[int] = Field(default_factory=list, max_length=7)

    @model_validator(mode="after")
    def validate_scope_and_platform_quantiles(self) -> StoreCandidateContext:
        if any(day < 1 or day > 7 for day in self.accepted_delivery_days):
            raise ValueError("accepted_delivery_days must use ISO weekday values from 1 to 7")
        if len(set(self.accepted_delivery_days)) != len(self.accepted_delivery_days):
            raise ValueError("accepted_delivery_days cannot contain duplicates")
        if self.bi_forecast is not None:
            bi = self.bi_forecast
            if bi.grain != ForecastGrain.STORE_SKU:
                raise ValueError("store-SKU replenishment requires a STORE_SKU BI result")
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
        if (p50 is None) != (self.platform_horizon_days is None):
            raise ValueError("platform forecast and horizon must be supplied together")
        if p50 is not None and p90 is not None and p90 < p50:
            raise ValueError("platform p90 must be greater than or equal to platform p50")
        return self


class HybridForecastEvidence(VersionedContract):
    """Auditable decomposition of BI baseline, platform adjustment, and final result."""

    forecast_id: UUID = Field(default_factory=uuid4)
    tenant_id: UUID
    store_id: UUID
    sku_bcu: str = Field(min_length=1, max_length=64)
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
    generated_at: AwareDateTime = Field(default_factory=lambda: datetime.now(UTC))
    data_cutoff: date | None = None
    unit: str = Field(default="units", pattern="^units$")
    drivers: list[ForecastDriver] = Field(default_factory=list)
    anomaly_flags: list[str] = Field(default_factory=list, max_length=20)
    source_versions: dict[str, str] = Field(default_factory=dict)
    limitations: list[str] = Field(default_factory=list)
    market_evidence: list[MarketEvidenceContext] = Field(default_factory=list, max_length=20)

    @model_validator(mode="after")
    def validate_intervals_and_baseline(self) -> HybridForecastEvidence:
        if self.final_p90_units < self.final_p50_units:
            raise ValueError("final_p90_units must be greater than or equal to final_p50_units")
        if (self.bi_baseline_p50_units is None) != (self.bi_baseline_p90_units is None):
            raise ValueError("BI baseline p50 and p90 must be supplied together")
        if (
            self.bi_baseline_p50_units is not None
            and self.bi_baseline_p90_units is not None
            and self.bi_baseline_p90_units < self.bi_baseline_p50_units
        ):
            raise ValueError("BI baseline p90 must be greater than or equal to p50")
        return self


class XAIExplanationEvidence(VersionedContract):
    """Deterministic evidence package supplied to narrative and manager-facing UX layers."""

    tenant_id: UUID
    store_id: UUID
    sku_bcu: str = Field(min_length=1, max_length=64)
    state: ForecastState
    source_summary: str = Field(min_length=1, max_length=240)
    horizon_days: int = Field(ge=1)
    interval_low_units: float = Field(ge=0.0)
    interval_high_units: float = Field(ge=0.0)
    confidence_score: float = Field(ge=0.0, le=1.0)
    data_cutoff: date | None = None
    positive_drivers: list[ForecastDriver] = Field(default_factory=list, max_length=10)
    opposing_drivers: list[ForecastDriver] = Field(default_factory=list, max_length=10)
    anomaly_flags: list[str] = Field(default_factory=list, max_length=20)
    evidence_references: list[str] = Field(default_factory=list, max_length=20)
    source_versions: dict[str, str] = Field(default_factory=dict)
    limitations: list[str] = Field(default_factory=list, max_length=20)
    market_evidence: list[MarketEvidenceContext] = Field(default_factory=list, max_length=20)

    @model_validator(mode="after")
    def validate_interval(self) -> XAIExplanationEvidence:
        if self.interval_high_units < self.interval_low_units:
            raise ValueError("XAI interval high must be greater than or equal to interval low")
        return self


class PolicyGateResult(BaseModel):
    approved_for_card: bool
    reason: str
    within_budget: bool
    meets_confidence: bool


class RestockCardPayload(VersionedContract):
    """Explainable proposed cart line; it never represents purchasing approval."""

    recommendation_id: UUID
    tenant_id: UUID
    store_id: UUID
    sku_bcu: str
    product_title: str
    batch_date: date
    status: str
    forecast: HybridForecastEvidence
    xai: XAIExplanationEvidence
    replenishment: ReplenishmentDecision
    narrative: NarrativeOutput
    used_dgx_llm: bool = False
