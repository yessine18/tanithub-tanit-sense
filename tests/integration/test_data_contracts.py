from datetime import UTC, date, datetime, timedelta
from uuid import uuid4

import pytest
from pydantic import ValidationError

from tanit_sense.agents.tools import BIForecastResult, ForecastGrain
from tanit_sense.domain.contracts import (
    AlertLifecycleState,
    AlertSeverity,
    BusinessAlertContract,
    CartLineContract,
    CartLineDecision,
    CartProposalContract,
    CartProposalState,
    FeedbackTargetType,
    ManagerFeedbackAction,
    ManagerFeedbackContract,
)
from tanit_sense.ingestion.contracts import (
    EvidenceDirection,
    ExternalMarketEvidenceRecord,
    ManagerPreferences,
    OperationalConstraints,
    PlatformSignalRecord,
    StoreLifecycleState,
    StoreProfileRecord,
    SupplierCatalogRecord,
)

NOW = datetime(2026, 11, 23, 10, tzinfo=UTC)


def test_store_profile_separates_preferences_and_constraints() -> None:
    tenant_id, store_id = uuid4(), uuid4()
    profile = StoreProfileRecord(
        tenant_id=tenant_id,
        store_id=store_id,
        name="Tanit Store",
        country_code="TN",
        region="Tunis",
        catchment_area="Grand Tunis",
        store_format="urban",
        lifecycle_state=StoreLifecycleState.COLD_START,
        manager_preferences=ManagerPreferences(
            risk_posture="BALANCED",
            primary_objective="AVAILABILITY",
            local_context="Weekend family traffic",
        ),
        operational_constraints=OperationalConstraints(
            accepted_delivery_days=[1, 4],
            logistics_mode="ZENLOGISTIQUES",
        ),
        updated_at=NOW,
    )
    assert profile.manager_preferences.primary_objective == "AVAILABILITY"
    assert profile.operational_constraints.accepted_delivery_days == [1, 4]


def test_platform_signal_requires_provenance_and_valid_times() -> None:
    signal = PlatformSignalRecord(
        tenant_id=uuid4(),
        store_id=uuid4(),
        sku_bcu="SKU-1",
        signal_name="category_interest",
        numeric_value=0.42,
        unit="normalized_score",
        event_at=NOW,
        observed_at=NOW + timedelta(minutes=2),
        source_system="TANITHUB",
        source_version="platform-1",
        provenance_ref="platform-event:123",
    )
    assert signal.observed_at > signal.event_at

    with pytest.raises(ValidationError, match="observed_at"):
        PlatformSignalRecord(
            **signal.model_dump(exclude={"signal_id", "observed_at"}),
            observed_at=NOW - timedelta(minutes=1),
        )


def test_bi_contract_enforces_scope_quantiles_and_feature_disclosure() -> None:
    valid = BIForecastResult(
        tenant_id=uuid4(),
        store_id=uuid4(),
        sku_bcu="SKU-1",
        horizon_days=7,
        generated_at=NOW,
        data_cutoff=date(2026, 11, 22),
        valid_until=date(2026, 11, 27),
        model_version="bi-1",
        p50_units=20,
        p90_units=30,
        confidence_score=0.8,
        confidence_definition="BI offline calibration score",
        feature_families={"sales_history", "seasonality"},
    )
    assert valid.grain == ForecastGrain.STORE_SKU
    assert "seasonality" in valid.feature_families

    with pytest.raises(ValidationError, match="p90_units"):
        BIForecastResult(
            **valid.model_dump(exclude={"forecast_id", "p50_units", "p90_units"}),
            p50_units=20,
            p90_units=10,
        )

    with pytest.raises(ValidationError, match="STORE_CATEGORY"):
        BIForecastResult(
            **valid.model_dump(exclude={"forecast_id", "grain", "sku_bcu", "category_id"}),
            grain=ForecastGrain.STORE_CATEGORY,
            sku_bcu="SKU-1",
            category_id="WOMEN",
        )


def test_contract_version_and_timezone_are_strict() -> None:
    with pytest.raises(ValidationError, match="contract_version"):
        ManagerPreferences(contract_version="2.0")

    with pytest.raises(ValidationError, match="timezone"):
        StoreProfileRecord(
            tenant_id=uuid4(),
            store_id=uuid4(),
            name="Store",
            country_code="TN",
            region="Tunis",
            catchment_area="Tunis",
            store_format="urban",
            lifecycle_state=StoreLifecycleState.ACTIVE,
            updated_at=datetime(2026, 11, 23, 10),
        )


def test_external_evidence_and_supplier_constraints() -> None:
    evidence = ExternalMarketEvidenceRecord(
        geo_zone="Grand Tunis",
        entity_type="CATEGORY",
        entity_id="WOMEN",
        evidence_type="WEB_TREND",
        direction=EvidenceDirection.POSITIVE,
        normalized_score=0.5,
        confidence_score=0.7,
        observed_at=NOW,
        valid_from=NOW,
        expires_at=NOW + timedelta(days=2),
        decay_model="LINEAR_48H",
        source_uri="https://example.test/evidence/1",
        source_version="trend-1",
        provenance_ref="provider-batch:123",
    )
    catalog = SupplierCatalogRecord(
        tenant_id=uuid4(),
        supplier_id=uuid4(),
        sku_bcu="SKU-1",
        carton_pack_qty=6,
        min_order_qty=12,
        base_wholesale_price_tnd=20,
        available_stock=100,
        delivery_lead_days=3,
        valid_on=date(2026, 11, 23),
    )
    assert evidence.normalized_score == 0.5
    assert catalog.min_order_qty % catalog.carton_pack_qty == 0


def test_alert_contract_has_scope_lifecycle_and_deduplication() -> None:
    alert = BusinessAlertContract(
        tenant_id=uuid4(),
        store_id=uuid4(),
        affected_entity_type="SKU",
        affected_entity_id="SKU-1",
        alert_type="FORECAST_RISK",
        severity=AlertSeverity.HIGH,
        confidence_score=0.81,
        evidence_window_start=NOW,
        evidence_window_end=NOW + timedelta(days=1),
        source_versions={"hybrid_model": "platform-1"},
        first_observed_at=NOW,
        last_observed_at=NOW,
        recommended_action="Review the proposed cart line",
        lifecycle_state=AlertLifecycleState.QUALIFIED,
        deduplication_key="tenant-store-sku-risk-v1",
    )
    assert alert.lifecycle_state == AlertLifecycleState.QUALIFIED


def test_cart_and_feedback_preserve_human_approval() -> None:
    recommendation_id = uuid4()
    line = CartLineContract(
        recommendation_id=recommendation_id,
        sku_bcu="SKU-1",
        original_recommended_quantity=12,
        proposed_quantity=12,
        approved_quantity=12,
        carton_pack_quantity=6,
        minimum_order_quantity=12,
        unit_cost_tnd=20,
        confidence_score=0.8,
        evidence_references=["forecast:123"],
        decision=CartLineDecision.ACCEPTED,
    )
    cart = CartProposalContract(
        tenant_id=uuid4(),
        store_id=uuid4(),
        created_at=NOW,
        expires_at=NOW + timedelta(hours=4),
        state=CartProposalState.APPROVED,
        lines=[line],
        approved_by_user_id=uuid4(),
        approved_at=NOW + timedelta(minutes=5),
    )
    assert cart.state == CartProposalState.APPROVED

    feedback = ManagerFeedbackContract(
        tenant_id=cart.tenant_id,
        store_id=cart.store_id,
        actor_user_id=cart.approved_by_user_id,
        target_type=FeedbackTargetType.CART_LINE,
        target_id=line.line_id,
        action=ManagerFeedbackAction.OVERRIDDEN,
        reason_code="LOCAL_STORE_KNOWLEDGE",
        original_quantity=12,
        final_quantity=18,
        occurred_at=NOW,
    )
    assert feedback.reason_code == "LOCAL_STORE_KNOWLEDGE"

    with pytest.raises(ValidationError, match="reason_code"):
        ManagerFeedbackContract(
            **feedback.model_dump(exclude={"feedback_id", "reason_code"}),
            reason_code=None,
        )
