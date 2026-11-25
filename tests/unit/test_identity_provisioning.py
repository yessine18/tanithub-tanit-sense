"""Security and lifecycle tests for provider-neutral tenant provisioning contracts."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from pydantic import ValidationError

from tanit_sense.core.security import PlatformRole
from tanit_sense.domain.actors import SubscriptionTier
from tanit_sense.domain.identity_provisioning import (
    ProvisioningAuthorization,
    RegistrationIntent,
    TenantInvitation,
    VerifiedIdentityEvidence,
    accept_tenant_invitation,
    build_tenant_provisioning_command,
    create_tenant_invitation,
)

NOW = datetime(2026, 11, 25, 10, tzinfo=UTC)


def _intent() -> RegistrationIntent:
    return RegistrationIntent(
        email=" Manager@Example.com ",
        store_name="Barsha Lac 2",
        country_code="TN",
        requested_at=NOW,
        expires_at=NOW + timedelta(hours=24),
        terms_version="terms-1",
        privacy_notice_version="privacy-1",
    )


def _identity(email: str = "manager@example.com") -> VerifiedIdentityEvidence:
    return VerifiedIdentityEvidence(
        issuer="https://identity.example.test",
        subject_ref="external-subject-123",
        email=email,
        email_verified=True,
        verified_at=NOW + timedelta(minutes=2),
        evidence_ref="identity-assertion:abc123",
    )


def _authorization() -> ProvisioningAuthorization:
    return ProvisioningAuthorization(
        authorization_ref="provisioning-policy:approval-123",
        subscription_tier=SubscriptionTier.PREMIUM,
        policy_version="policy-1",
        authorized_at=NOW + timedelta(minutes=3),
        expires_at=NOW + timedelta(hours=2),
    )


def test_registration_rejects_client_owned_security_fields() -> None:
    payload = _intent().model_dump()
    payload["tenant_id"] = uuid4()
    payload["role"] = PlatformRole.TENANT_ADMIN

    with pytest.raises(ValidationError, match="Extra inputs are not permitted"):
        RegistrationIntent.model_validate(payload)


def test_verified_and_authorized_registration_builds_server_scoped_command() -> None:
    intent = _intent()
    tenant_id = uuid4()
    admin_user_id = uuid4()

    command = build_tenant_provisioning_command(
        intent=intent,
        identity=_identity(),
        authorization=_authorization(),
        tenant_id=tenant_id,
        initial_admin_user_id=admin_user_id,
        now=NOW + timedelta(minutes=5),
    )

    assert intent.email == "manager@example.com"
    assert command.tenant_id == tenant_id
    assert command.store_id == tenant_id
    assert command.initial_admin_user_id == admin_user_id
    assert command.initial_role == PlatformRole.TENANT_ADMIN
    assert command.subscription_tier == SubscriptionTier.PREMIUM
    dumped = command.model_dump()
    assert "password" not in dumped
    assert "access_token" not in dumped


@pytest.mark.parametrize(
    ("identity", "now", "message"),
    [
        (
            VerifiedIdentityEvidence(
                issuer="https://identity.example.test",
                subject_ref="external-subject-123",
                email="manager@example.com",
                email_verified=False,
                verified_at=NOW,
                evidence_ref="identity-assertion:abc123",
            ),
            NOW + timedelta(minutes=5),
            "verified email ownership",
        ),
        (_identity("attacker@example.com"), NOW + timedelta(minutes=5), "does not match"),
        (_identity(), NOW + timedelta(days=2), "registration intent is not active"),
    ],
)
def test_unverified_mismatched_or_expired_registration_is_blocked(
    identity: VerifiedIdentityEvidence,
    now: datetime,
    message: str,
) -> None:
    with pytest.raises(ValueError, match=message):
        build_tenant_provisioning_command(
            intent=_intent(),
            identity=identity,
            authorization=_authorization(),
            tenant_id=uuid4(),
            initial_admin_user_id=uuid4(),
            now=now,
        )


def test_only_tenant_admin_can_invite_and_only_tenant_roles_are_assignable() -> None:
    with pytest.raises(ValueError, match="only TENANT_ADMIN"):
        create_tenant_invitation(
            authenticated_tenant_id=uuid4(),
            invited_by_user_id=uuid4(),
            inviter_role=PlatformRole.TENANT_VIEWER,
            invited_email="buyer@example.com",
            assigned_role=PlatformRole.TENANT_PURCHASER,
            created_at=NOW,
            expires_at=NOW + timedelta(days=2),
        )

    with pytest.raises(ValidationError, match="tenant role"):
        TenantInvitation(
            tenant_id=uuid4(),
            invited_email="ops@example.com",
            assigned_role=PlatformRole.PLATFORM_ADMIN,
            invited_by_user_id=uuid4(),
            created_at=NOW,
            expires_at=NOW + timedelta(days=2),
        )


def test_invitation_acceptance_requires_matching_verified_identity() -> None:
    tenant_id = uuid4()
    invitation = create_tenant_invitation(
        authenticated_tenant_id=tenant_id,
        invited_by_user_id=uuid4(),
        inviter_role=PlatformRole.TENANT_ADMIN,
        invited_email="buyer@example.com",
        assigned_role=PlatformRole.TENANT_PURCHASER,
        created_at=NOW,
        expires_at=NOW + timedelta(days=2),
    )

    membership = accept_tenant_invitation(
        invitation=invitation,
        identity=_identity("buyer@example.com"),
        accepted_user_id=uuid4(),
        now=NOW + timedelta(minutes=5),
    )
    assert membership.tenant_id == tenant_id
    assert membership.role == PlatformRole.TENANT_PURCHASER

    with pytest.raises(ValueError, match="does not match"):
        accept_tenant_invitation(
            invitation=invitation,
            identity=_identity("attacker@example.com"),
            accepted_user_id=uuid4(),
            now=NOW + timedelta(minutes=5),
        )
