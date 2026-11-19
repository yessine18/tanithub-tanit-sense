from datetime import UTC, date, datetime
from uuid import uuid4

import pytest
from pydantic import ValidationError

from tanit_sense.agents.tools import BIForecastResult
from tanit_sense.ingestion.contracts import (
    ExternalMarketEvidenceRecord,
    PlatformSignalRecord,
    StoreProfileRecord,
    SupplierCatalogRecord,
)


def test_current_scope_contracts() -> None:
    tenant_id, store_id = uuid4(), uuid4()
    profile = StoreProfileRecord(
        tenant_id=tenant_id,
        store_id=store_id,
        name="Tanit Store",
        catchment_area="Grand Tunis",
        store_format="urban",
        manager_preferences={"risk_tolerance": "medium"},
        updated_at=datetime.now(UTC),
    )
    signal = PlatformSignalRecord(
        tenant_id=tenant_id,
        store_id=store_id,
        signal_name="category_interest",
        numeric_value=0.42,
        observed_at=datetime.now(UTC),
        source_version="platform-1",
    )
    assert profile.store_id == signal.store_id


def test_bi_quantile_order_is_enforced() -> None:
    with pytest.raises(ValidationError, match="p90_units"):
        BIForecastResult(
            tenant_id=uuid4(),
            store_id=uuid4(),
            sku_bcu="SKU-1",
            horizon_days=7,
            generated_at=datetime.now(UTC),
            data_cutoff=date(2026, 11, 18),
            valid_until=date(2026, 11, 22),
            model_version="bi-1",
            p50_units=20,
            p90_units=10,
            confidence_score=0.8,
        )


def test_external_evidence_and_supplier_constraints() -> None:
    evidence = ExternalMarketEvidenceRecord(
        geo_zone="Grand Tunis",
        evidence_type="trend",
        normalized_score=0.5,
        observed_at=datetime.now(UTC),
        expires_at=datetime.now(UTC),
        source_uri="https://example.test/evidence/1",
        source_version="trend-1",
    )
    catalog = SupplierCatalogRecord(
        supplier_id=uuid4(),
        sku_bcu="SKU-1",
        carton_pack_qty=6,
        min_order_qty=12,
        base_wholesale_price_tnd=20,
        available_stock=100,
        delivery_lead_days=3,
        valid_on=date(2026, 11, 19),
    )
    assert evidence.normalized_score == 0.5
    assert catalog.min_order_qty % catalog.carton_pack_qty == 0
