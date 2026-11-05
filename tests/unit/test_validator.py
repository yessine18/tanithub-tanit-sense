from datetime import date
from uuid import uuid4

import pytest

from tanit_sense.core.exceptions import (
    BudgetExceededException,
    DataQualityException,
    TanitSenseException,
    TenantAuthorizationException,
    UpstreamSourcingException,
)
from tanit_sense.domain.actors import LogisticsMode, StoreTenant, SubscriptionTier
from tanit_sense.ingestion.validator import IngestionValidator


def test_compute_file_hash():
    payload = b"store_id,date,sku_bcu,units_sold\n1,2026-11-01,SKU01,10\n"
    hash_val = IngestionValidator.compute_file_hash(payload)
    assert isinstance(hash_val, str)
    assert len(hash_val) == 64  # SHA-256 produces 64 hex characters
    # Hashing identical bytes produces identical hash
    assert hash_val == IngestionValidator.compute_file_hash(payload)


def test_check_duplicate_batch():
    processed_hashes = {
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "8dc7ef94ced97b3b17f944fe33a4ddcc8f8d3d167d0442754387cddaa95665ad",
    }
    # Known hash is recognized as duplicate
    assert IngestionValidator.check_duplicate_batch(
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        processed_hashes,
    )
    # Unseen hash is not flagged as duplicate
    assert not IngestionValidator.check_duplicate_batch("new_unseen_hash_value", processed_hashes)


def test_verify_data_freshness_passes_for_fresh_data():
    current_date = date(2026, 11, 3)
    latest_batch_date = date(2026, 11, 2)  # 1 day delta (<= 48h)
    assert IngestionValidator.verify_data_freshness(latest_batch_date, current_date)


def test_verify_data_freshness_trips_circuit_breaker_on_stale_data():
    current_date = date(2026, 11, 10)
    stale_batch_date = date(2026, 11, 5)  # 5 days delta (> 48h)

    with pytest.raises(DataQualityException) as exc_info:
        IngestionValidator.verify_data_freshness(stale_batch_date, current_date)

    assert exc_info.value.circuit_tripped
    assert "Data staleness (5 days) exceeds threshold" in str(exc_info.value)


def test_domain_exceptions_hierarchy():
    e1 = TanitSenseException("Base error", code="BASE_ERR")
    assert e1.code == "BASE_ERR"

    e2 = TenantAuthorizationException()
    assert e2.code == "UNAUTHORIZED_TENANT"

    e3 = UpstreamSourcingException("Upstream stock depleted")
    assert e3.code == "UPSTREAM_SOURCING_ERROR"

    e4 = BudgetExceededException("Budget cap hit")
    assert e4.code == "BUDGET_CAP_EXCEEDED"


def test_store_tenant_domain_model():
    store_id = uuid4()
    tenant = StoreTenant(
        store_id=store_id,
        name="Magasin Grand Tunis #1",
        geo_zone="GRAND_TUNIS",
        governorate="TUNIS",
        subscription_tier=SubscriptionTier.PREMIUM_TANITHUB,
        logistics_mode=LogisticsMode.INTEGRATED_WAAS,
        monthly_budget_cap_tnd=15000.0,
    )
    assert tenant.store_id == store_id
    assert tenant.subscription_tier == "PREMIUM_TANITHUB"
    assert tenant.logistics_mode == "INTEGRATED_WAAS"
    assert tenant.monthly_budget_cap_tnd == 15000.0
