"""Persist complete store onboarding profiles and operational constraints.

Revision ID: 0005_store_profiles
Revises: 0004_bi_intake
Create Date: 2026-11-24
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0005_store_profiles"
down_revision: str | Sequence[str] | None = "0004_bi_intake"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Add the governed profile fields used by authenticated onboarding."""
    op.add_column(
        "store_profiles",
        sa.Column("name", sa.String(200), nullable=False, server_default="Legacy store profile"),
    )
    op.add_column(
        "store_profiles",
        sa.Column("country_code", sa.String(2), nullable=False, server_default="TN"),
    )
    op.add_column("store_profiles", sa.Column("region", sa.String(120), nullable=True))
    op.add_column("store_profiles", sa.Column("primary_category", sa.String(80), nullable=True))
    op.add_column(
        "store_profiles",
        sa.Column("lifecycle_state", sa.String(32), nullable=False, server_default="COLD_START"),
    )
    op.add_column(
        "store_profiles",
        sa.Column(
            "constraints_json",
            sa.JSON(),
            nullable=False,
            server_default=sa.text("'{}'::json"),
        ),
    )
    op.add_column(
        "store_profiles",
        sa.Column(
            "source_system",
            sa.String(80),
            nullable=False,
            server_default="LEGACY_PROFILE_MIGRATION",
        ),
    )
    op.execute(sa.text("ALTER TABLE store_profiles NO FORCE ROW LEVEL SECURITY"))
    op.execute(sa.text("UPDATE store_profiles SET region = catchment_area WHERE region IS NULL"))
    op.execute(sa.text("ALTER TABLE store_profiles FORCE ROW LEVEL SECURITY"))
    op.alter_column("store_profiles", "region", nullable=False)
    for column in (
        "name",
        "country_code",
        "lifecycle_state",
        "constraints_json",
        "source_system",
    ):
        op.alter_column("store_profiles", column, server_default=None)


def downgrade() -> None:
    """Remove fields unsupported by the earlier profile schema."""
    for column in (
        "source_system",
        "constraints_json",
        "lifecycle_state",
        "primary_category",
        "region",
        "country_code",
        "name",
    ):
        op.drop_column("store_profiles", column)
