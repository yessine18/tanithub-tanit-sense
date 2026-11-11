"""Append-only cryptographic audit logging service for HITL & procurement governance."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from tanit_sense.core.security import PlatformRole, hash_canonical_payload
from tanit_sense.infrastructure.db.models import AuditLogModel


class AuditLogger:
    """Writes immutable SHA-256 checksummed governance records inside tenant transactions."""

    @staticmethod
    async def record_event(
        session: AsyncSession,
        *,
        tenant_id: UUID,
        actor_user_id: UUID,
        actor_role: PlatformRole,
        action: str,
        entity_type: str,
        entity_id: str,
        payload: dict[str, object],
    ) -> AuditLogModel:
        """Append one tamper-evident audit entry within active tenant session."""
        digest = hash_canonical_payload(
            {
                "tenant_id": str(tenant_id),
                "actor_user_id": str(actor_user_id),
                "actor_role": actor_role.value,
                "action": action,
                "entity_type": entity_type,
                "entity_id": entity_id,
                "payload": payload,
            }
        )
        entry = AuditLogModel(
            tenant_id=tenant_id,
            actor_user_id=actor_user_id,
            actor_role=actor_role.value,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            payload_json=payload,
            payload_sha256=digest,
        )
        session.add(entry)
        await session.flush()
        return entry
