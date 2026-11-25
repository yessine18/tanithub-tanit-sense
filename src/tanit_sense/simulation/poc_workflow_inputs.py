"""Development-only read adapter for packaged synthetic workflow inputs."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from functools import lru_cache
from importlib.resources import files
from typing import Literal
from uuid import UUID

from pydantic import Field, model_validator

from tanit_sense.agents.tools import ForecastDriver
from tanit_sense.application.workflow_execution import (
    WorkflowExecutionUnavailable,
    WorkflowNumericalInputs,
)
from tanit_sense.domain.candidate_readiness import (
    OperationalSnapshot,
    PlatformQuantitativeMode,
    PlatformQuantitativeOutput,
)
from tanit_sense.domain.contracts import VersionedContract
from tanit_sense.domain.evidence_assembly import StoreEvidenceInputs
from tanit_sense.domain.orchestration_entry import (
    StoreWorkflowScope,
    StoreWorkflowTargetType,
)
from tanit_sense.domain.store_agent import StoreAgentContext
from tanit_sense.ingestion.contracts import (
    EvidenceDirection,
    ExternalMarketEvidenceRecord,
    SupplierCatalogRecord,
)


class POCForecastDriver(VersionedContract):
    feature: str = Field(min_length=1, max_length=120)
    feature_family: str = Field(min_length=1, max_length=120)
    contribution_units: float


class POCPlatformForecast(VersionedContract):
    horizon_days: int = Field(ge=1, le=365)
    p50_units: float = Field(ge=0.0)
    p90_units: float = Field(ge=0.0)
    confidence_score: float = Field(ge=0.0, le=1.0)
    model_version: str = Field(min_length=1, max_length=120)
    drivers: list[POCForecastDriver] = Field(default_factory=list, max_length=20)
    limitations: list[str] = Field(default_factory=list, max_length=10)

    @model_validator(mode="after")
    def validate_interval(self) -> POCPlatformForecast:
        if self.p90_units < self.p50_units:
            raise ValueError("POC platform p90 must be greater than or equal to p50")
        return self


class POCExternalEvidence(VersionedContract):
    evidence_type: str = Field(min_length=1, max_length=80)
    feature_family: str = Field(min_length=1, max_length=120)
    direction: EvidenceDirection
    normalized_score: float = Field(ge=-1.0, le=1.0)
    confidence_score: float = Field(ge=0.0, le=1.0)
    observed_age_hours: float = Field(ge=0.0, le=168.0)
    valid_from_age_hours: float = Field(ge=0.0, le=168.0)
    expires_in_hours: float = Field(gt=0.0, le=720.0)
    decay_model: str = Field(min_length=1, max_length=80)
    source_uri: str = Field(min_length=1, max_length=500)
    source_version: str = Field(min_length=1, max_length=120)

    @model_validator(mode="after")
    def validate_time_and_direction(self) -> POCExternalEvidence:
        if self.valid_from_age_hours < self.observed_age_hours:
            raise ValueError("POC evidence valid_from must not follow observed_at")
        if self.direction == EvidenceDirection.POSITIVE and self.normalized_score < 0:
            raise ValueError("positive POC evidence cannot have a negative score")
        if self.direction == EvidenceDirection.NEGATIVE and self.normalized_score > 0:
            raise ValueError("negative POC evidence cannot have a positive score")
        if self.direction == EvidenceDirection.NEUTRAL and self.normalized_score != 0:
            raise ValueError("neutral POC evidence requires a zero score")
        return self


class POCWorkflowItem(VersionedContract):
    sku_bcu: str = Field(min_length=1, max_length=64)
    product_title: str = Field(min_length=1, max_length=200)
    current_on_hand: int = Field(ge=0)
    in_transit_units: int = Field(ge=0)
    committed_units: int = Field(ge=0)
    unit_retail_price_tnd: float = Field(gt=0.0)
    std_lead_time_days: float = Field(ge=0.0)
    supplier_id: UUID
    carton_pack_qty: int = Field(ge=1)
    min_order_qty: int = Field(ge=1)
    base_wholesale_price_tnd: float = Field(gt=0.0)
    available_stock: int = Field(ge=0)
    delivery_lead_days: int = Field(ge=1)
    platform_forecast: POCPlatformForecast
    external_evidence: list[POCExternalEvidence] = Field(default_factory=list, max_length=20)

    @model_validator(mode="after")
    def validate_pack_and_moq(self) -> POCWorkflowItem:
        if self.min_order_qty % self.carton_pack_qty != 0:
            raise ValueError("POC MOQ must be a carton-pack multiple")
        return self


class POCWorkflowInputFixture(VersionedContract):
    fixture_id: str = Field(min_length=1, max_length=120)
    fixture_version: str = Field(min_length=1, max_length=120)
    synthetic_only: Literal[True]
    accuracy_claims_permitted: Literal[False]
    purpose: str = Field(min_length=1, max_length=500)
    items: list[POCWorkflowItem] = Field(min_length=1, max_length=20)

    @model_validator(mode="after")
    def validate_unique_skus(self) -> POCWorkflowInputFixture:
        skus = [item.sku_bcu for item in self.items]
        if len(skus) != len(set(skus)):
            raise ValueError("POC workflow fixture SKUs must be unique")
        return self


@lru_cache(maxsize=1)
def load_poc_workflow_input_fixture() -> POCWorkflowInputFixture:
    path = files("tanit_sense.simulation").joinpath("fixtures", "v1", "workflow_inputs.json")
    return POCWorkflowInputFixture.model_validate_json(path.read_text(encoding="utf-8"))


class LocalPOCWorkflowInputProvider:
    """Scope a packaged synthetic template to one authenticated local-development store."""

    def __init__(
        self,
        *,
        environment: str,
        enabled: bool,
        enable_platform_forecast: bool = False,
        enable_external_market_evidence: bool = False,
    ) -> None:
        self._environment = environment.strip().lower()
        self._enabled = enabled
        self._enable_platform_forecast = enable_platform_forecast
        self._enable_external_market_evidence = enable_external_market_evidence

    async def collect(
        self,
        *,
        context: StoreAgentContext,
        scope: StoreWorkflowScope,
    ) -> WorkflowNumericalInputs:
        if not self._enabled or self._environment != "development":
            raise WorkflowExecutionUnavailable("Local POC workflow inputs are disabled")
        if scope.target_type != StoreWorkflowTargetType.SKU or scope.target_id is None:
            raise WorkflowExecutionUnavailable(
                "Local POC workflow inputs require an explicit SKU target"
            )

        fixture = load_poc_workflow_input_fixture()
        item = next((row for row in fixture.items if row.sku_bcu == scope.target_id), None)
        if item is None:
            raise WorkflowExecutionUnavailable(
                f"No packaged POC input exists for SKU {scope.target_id}"
            )

        now = datetime.now(UTC)
        provenance = f"poc-fixture:{fixture.fixture_id}:{fixture.fixture_version}:{item.sku_bcu}"
        operational = OperationalSnapshot(
            tenant_id=context.tenant_id,
            store_id=context.store_id,
            sku_bcu=item.sku_bcu,
            product_title=item.product_title,
            current_on_hand=item.current_on_hand,
            in_transit_units=item.in_transit_units,
            committed_units=item.committed_units,
            unit_retail_price_tnd=item.unit_retail_price_tnd,
            std_lead_time_days=item.std_lead_time_days,
            captured_at=now,
            source_system="TANIT_SENSE_POC_FIXTURE",
            source_version=fixture.fixture_version,
            provenance_ref=provenance,
        )
        supplier = SupplierCatalogRecord(
            tenant_id=context.tenant_id,
            supplier_id=item.supplier_id,
            sku_bcu=item.sku_bcu,
            carton_pack_qty=item.carton_pack_qty,
            min_order_qty=item.min_order_qty,
            base_wholesale_price_tnd=item.base_wholesale_price_tnd,
            available_stock=item.available_stock,
            delivery_lead_days=item.delivery_lead_days,
            valid_on=now.date(),
        )
        external_records: list[ExternalMarketEvidenceRecord] = []
        if self._enable_external_market_evidence:
            external_records = [
                ExternalMarketEvidenceRecord(
                    tenant_id=context.tenant_id,
                    store_id=context.store_id,
                    geo_zone=context.region,
                    entity_type="SKU",
                    entity_id=item.sku_bcu,
                    evidence_type=evidence.evidence_type,
                    feature_family=evidence.feature_family,
                    direction=evidence.direction,
                    normalized_score=evidence.normalized_score,
                    confidence_score=evidence.confidence_score,
                    observed_at=now - timedelta(hours=evidence.observed_age_hours),
                    valid_from=now - timedelta(hours=evidence.valid_from_age_hours),
                    expires_at=now + timedelta(hours=evidence.expires_in_hours),
                    decay_model=evidence.decay_model,
                    source_uri=evidence.source_uri,
                    source_version=evidence.source_version,
                    provenance_ref=(f"{provenance}:external:{evidence.feature_family}"),
                )
                for evidence in item.external_evidence
            ]
        external_provenance = {
            record.feature_family: record.provenance_ref
            for record in external_records
            if record.feature_family is not None
        }
        platform_output: PlatformQuantitativeOutput | None = None
        if self._enable_platform_forecast:
            simulated = item.platform_forecast
            platform_output = PlatformQuantitativeOutput(
                tenant_id=context.tenant_id,
                store_id=context.store_id,
                sku_bcu=item.sku_bcu,
                mode=PlatformQuantitativeMode.STANDALONE_FORECAST,
                horizon_days=simulated.horizon_days,
                forecast_p50_units=simulated.p50_units,
                forecast_p90_units=simulated.p90_units,
                confidence_score=simulated.confidence_score,
                model_version=simulated.model_version,
                generated_at=now,
                valid_until=now.date() + timedelta(days=simulated.horizon_days),
                provenance_ref=f"{provenance}:platform-forecast",
                drivers=[
                    ForecastDriver(
                        feature=driver.feature,
                        feature_family=driver.feature_family,
                        contribution_units=driver.contribution_units,
                        evidence_ref=external_provenance.get(
                            driver.feature_family,
                            f"{provenance}:driver:{index}",
                        ),
                        model_version=simulated.model_version,
                    )
                    for index, driver in enumerate(simulated.drivers, start=1)
                ],
                limitations=simulated.limitations,
            )

        return WorkflowNumericalInputs(
            evidence=StoreEvidenceInputs(
                external_evidence=external_records,
                supplier_constraints=[supplier],
            ),
            operational=operational,
            platform_output=platform_output,
        )


__all__ = [
    "LocalPOCWorkflowInputProvider",
    "POCForecastDriver",
    "POCExternalEvidence",
    "POCPlatformForecast",
    "POCWorkflowInputFixture",
    "POCWorkflowItem",
    "load_poc_workflow_input_fixture",
]
