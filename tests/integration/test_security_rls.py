"""PostgreSQL Row-Level Security (RLS) policy, metadata, and live isolation tests (INV-03)."""

from __future__ import annotations

import asyncio
import os
import socket
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import AsyncMock
from urllib.parse import urlparse
from uuid import uuid4

import pytest
from alembic.config import Config
from sqlalchemy import select, text
from sqlalchemy.exc import DBAPIError

from alembic import command
from tanit_sense.core.security import PlatformRole
from tanit_sense.infrastructure.audit import AuditLogger
from tanit_sense.infrastructure.db import (
    TENANT_SCOPED_TABLES,
    Base,
    PlatformSignalModel,
    TenantModel,
    create_async_engine_from_url,
    create_session_factory,
    disable_rls_statements,
    enable_rls_statements,
    set_tenant_context,
)


def _postgres_reachable(db_url: str) -> bool:
    """Probe TCP connectivity briefly without hanging when Postgres is absent locally."""
    parsed = urlparse(db_url)
    host = parsed.hostname or "localhost"
    port = parsed.port or 5432
    try:
        with socket.create_connection((host, port), timeout=1.0):
            return True
    except OSError:
        return False


@pytest.mark.security
def test_every_tenant_orm_table_has_fail_closed_rls_policies() -> None:
    """All tenant-scoped ORM tables must declare tenant_id and fail-closed RLS DDL."""
    expected_public_tables = {"external_market_evidence"}
    model_tables = set(Base.metadata.tables.keys())
    tenant_model_tables = model_tables - expected_public_tables
    assert set(TENANT_SCOPED_TABLES) == tenant_model_tables

    for tbl in TENANT_SCOPED_TABLES:
        assert "tenant_id" in Base.metadata.tables[tbl].columns

    enable_sql = "\n".join(enable_rls_statements())
    disable_sql = "\n".join(disable_rls_statements())
    for tbl in TENANT_SCOPED_TABLES:
        assert f"ALTER TABLE {tbl} ENABLE ROW LEVEL SECURITY" in enable_sql
        assert f"ALTER TABLE {tbl} FORCE ROW LEVEL SECURITY" in enable_sql
        assert "NULLIF(CURRENT_SETTING('app.current_tenant_id', true), '')::uuid" in enable_sql
        assert f"DROP POLICY IF EXISTS tenant_isolation_policy ON {tbl}" in disable_sql


@pytest.mark.security
@pytest.mark.asyncio
async def test_set_tenant_context_uses_parameterized_local_set_config() -> None:
    """Tenant session setter must bind UUID via parameters rather than string interpolation."""
    session = AsyncMock()
    tenant_id = uuid4()
    await set_tenant_context(session, tenant_id)
    session.execute.assert_awaited_once()
    call_args = session.execute.await_args
    assert call_args is not None
    stmt, params = call_args.args
    assert "set_config('app.current_tenant_id', :tenant_id, true)" in str(stmt)
    assert params == {"tenant_id": str(tenant_id)}


@pytest.mark.security
@pytest.mark.asyncio
async def test_audit_logger_hashes_canonical_payload_deterministically() -> None:
    """Verify append-only audit logger produces deterministic 64-char SHA-256 digests."""

    class _DummySession:
        def __init__(self) -> None:
            self.added: list[object] = []

        def add(self, obj: object) -> None:
            self.added.append(obj)

        async def flush(self) -> None:
            return None

    sess = _DummySession()
    tid, uid = uuid4(), uuid4()
    entry1 = await AuditLogger.record_event(
        sess,  # type: ignore[arg-type]
        tenant_id=tid,
        actor_user_id=uid,
        actor_role=PlatformRole.TENANT_PURCHASER,
        action="APPROVE_RESTOCK",
        entity_type="recommendation",
        entity_id="rec-1",
        payload={"qty": 24, "sku": "5000004039902"},
    )
    entry2 = await AuditLogger.record_event(
        sess,  # type: ignore[arg-type]
        tenant_id=tid,
        actor_user_id=uid,
        actor_role=PlatformRole.TENANT_PURCHASER,
        action="APPROVE_RESTOCK",
        entity_type="recommendation",
        entity_id="rec-1",
        payload={"sku": "5000004039902", "qty": 24},
    )
    assert len(entry1.payload_sha256) == 64
    assert entry1.payload_sha256 == entry2.payload_sha256


@pytest.mark.security
@pytest.mark.integration
@pytest.mark.asyncio
async def test_live_postgres_rls_isolates_tenants_and_blocks_cross_tenant_write() -> None:
    """Live PostgreSQL 16 RLS penetration check (runs in CI when Postgres is active)."""
    db_url = os.environ.get("DATABASE_URL", "")
    if not db_url.startswith("postgresql") or not _postgres_reachable(db_url):
        pytest.skip("Live PostgreSQL instance not reachable in local host environment")

    repo_root = Path(__file__).resolve().parents[2]
    alembic_cfg = Config(str(repo_root / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(repo_root / "alembic"))
    await asyncio.to_thread(command.upgrade, alembic_cfg, "head")

    engine = create_async_engine_from_url(db_url)
    session_factory = create_session_factory(engine)
    tenant_a = uuid4()
    tenant_b = uuid4()
    role_name = "tanitsense_rls_tester"

    try:
        async with session_factory() as setup_sess:
            async with setup_sess.begin():
                await setup_sess.execute(
                    text(
                        f"DO $$ BEGIN "
                        f"IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{role_name}') "
                        f"THEN CREATE ROLE {role_name} NOSUPERUSER NOBYPASSRLS NOLOGIN; "
                        f"END IF; END $$;"
                    )
                )
                await setup_sess.execute(text(f"GRANT USAGE ON SCHEMA public TO {role_name};"))
                await setup_sess.execute(
                    text(
                        "GRANT SELECT, INSERT, UPDATE, DELETE "
                        f"ON ALL TABLES IN SCHEMA public TO {role_name};"
                    )
                )

        # Insert Tenant A and Tenant B rows under non-superuser RLS role
        async with session_factory() as sess_a:
            async with sess_a.begin():
                await sess_a.execute(text(f"SET LOCAL ROLE {role_name};"))
                await set_tenant_context(sess_a, tenant_a)
                sess_a.add(
                    TenantModel(
                        tenant_id=tenant_a,
                        name="Store A",
                        geo_zone="SFAX",
                        governorate="Sfax",
                    )
                )
                sess_a.add(
                    PlatformSignalModel(
                        tenant_id=tenant_a,
                        store_id=tenant_a,
                        sku_bcu="SKU-A",
                        signal_name="category_interest",
                        numeric_value=0.5,
                        observed_at=datetime(2026, 11, 10, tzinfo=UTC),
                        source_version="platform-1",
                    )
                )

        async with session_factory() as sess_b:
            async with sess_b.begin():
                await sess_b.execute(text(f"SET LOCAL ROLE {role_name};"))
                await set_tenant_context(sess_b, tenant_b)
                sess_b.add(
                    TenantModel(
                        tenant_id=tenant_b,
                        name="Store B",
                        geo_zone="GRAND_TUNIS",
                        governorate="Tunis",
                    )
                )
                sess_b.add(
                    PlatformSignalModel(
                        tenant_id=tenant_b,
                        store_id=tenant_b,
                        sku_bcu="SKU-B",
                        signal_name="category_interest",
                        numeric_value=0.8,
                        observed_at=datetime(2026, 11, 10, tzinfo=UTC),
                        source_version="platform-1",
                    )
                )

        # Tenant A sees strictly Tenant A
        async with session_factory() as verify_a:
            async with verify_a.begin():
                await verify_a.execute(text(f"SET LOCAL ROLE {role_name};"))
                await set_tenant_context(verify_a, tenant_a)
                rows_a = (await verify_a.scalars(select(PlatformSignalModel))).all()
                assert len(rows_a) == 1
                assert rows_a[0].tenant_id == tenant_a
                assert rows_a[0].sku_bcu == "SKU-A"

        # Unset tenant returns zero rows (fail-closed)
        async with session_factory() as verify_unset:
            async with verify_unset.begin():
                await verify_unset.execute(text(f"SET LOCAL ROLE {role_name};"))
                await verify_unset.execute(
                    text("SELECT set_config('app.current_tenant_id', '', true)")
                )
                rows_unset = (await verify_unset.scalars(select(PlatformSignalModel))).all()
                assert rows_unset == []

        # Cross-tenant write rejected by PostgreSQL kernel WITH CHECK policy
        with pytest.raises(DBAPIError):
            async with session_factory() as spoof_sess:
                async with spoof_sess.begin():
                    await spoof_sess.execute(text(f"SET LOCAL ROLE {role_name};"))
                    await set_tenant_context(spoof_sess, tenant_a)
                    spoof_sess.add(
                        PlatformSignalModel(
                            tenant_id=tenant_b,
                            store_id=tenant_b,
                            sku_bcu="SPOOF",
                            signal_name="category_interest",
                            numeric_value=1.0,
                            observed_at=datetime(2026, 11, 11, tzinfo=UTC),
                            source_version="platform-1",
                        )
                    )
    finally:
        await engine.dispose()
