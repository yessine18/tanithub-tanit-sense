"""Provider-neutral identity verification and tenant-provisioning contracts."""

from __future__ import annotations

from enum import StrEnum
from uuid import UUID, uuid4

from pydantic import Field, field_validator, model_validator

from tanit_sense.core.security import PlatformRole
from tanit_sense.domain.actors import SubscriptionTier
from tanit_sense.domain.contracts import AwareDateTime, VersionedContract


def normalize_email(value: str) -> str:
    """Normalize an email identifier without pretending to verify ownership."""
    normalized = value.strip().casefold()
    if len(normalized) > 254 or normalized.count("@") != 1 or " " in normalized:
        raise ValueError("email must be a valid normalized address")
    local, domain = normalized.split("@", maxsplit=1)
    if not local or not domain or domain.startswith(".") or domain.endswith("."):
        raise ValueError("email must be a valid normalized address")
    return normalized


class RegistrationState(StrEnum):
    PENDING_VERIFICATION = "PENDING_VERIFICATION"
    READY_FOR_PROVISIONING = "READY_FOR_PROVISIONING"
    PROVISIONED = "PROVISIONED"
    REJECTED = "REJECTED"
    EXPIRED = "EXPIRED"


class InvitationState(StrEnum):
    PENDING = "PENDING"
    ACCEPTED = "ACCEPTED"
    REVOKED = "REVOKED"
    EXPIRED = "EXPIRED"


class RegistrationIntent(VersionedContract):
    """Public registration data; privileged identity fields are deliberately absent."""

    registration_intent_id: UUID = Field(default_factory=uuid4)
    email: str = Field(min_length=3, max_length=254)
    store_name: str = Field(min_length=1, max_length=200)
    country_code: str = Field(min_length=2, max_length=2, pattern="^[A-Z]{2}$")
    requested_at: AwareDateTime
    expires_at: AwareDateTime
    terms_version: str = Field(min_length=1, max_length=40)
    privacy_notice_version: str = Field(min_length=1, max_length=40)
    state: RegistrationState = RegistrationState.PENDING_VERIFICATION

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        return normalize_email(value)

    @model_validator(mode="after")
    def validate_window_and_state(self) -> RegistrationIntent:
        if self.expires_at <= self.requested_at:
            raise ValueError("registration intent must expire after requested_at")
        if self.state != RegistrationState.PENDING_VERIFICATION:
            raise ValueError("new registration intents must begin pending verification")
        return self


class VerifiedIdentityEvidence(VersionedContract):
    """Minimal verified assertion metadata; credentials and provider tokens are excluded."""

    issuer: str = Field(min_length=1, max_length=200)
    subject_ref: str = Field(min_length=8, max_length=256)
    email: str = Field(min_length=3, max_length=254)
    email_verified: bool
    verified_at: AwareDateTime
    evidence_ref: str = Field(min_length=8, max_length=500)

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        return normalize_email(value)


class ProvisioningAuthorization(VersionedContract):
    """Opaque business authorization supplied by an approved provisioning policy."""

    authorization_ref: str = Field(min_length=8, max_length=500)
    subscription_tier: SubscriptionTier
    policy_version: str = Field(min_length=1, max_length=80)
    authorized_at: AwareDateTime
    expires_at: AwareDateTime

    @model_validator(mode="after")
    def validate_window(self) -> ProvisioningAuthorization:
        if self.expires_at <= self.authorized_at:
            raise ValueError("provisioning authorization must expire after authorized_at")
        return self


class TenantProvisioningCommand(VersionedContract):
    """Trusted command emitted only after identity and policy checks pass."""

    command_id: UUID = Field(default_factory=uuid4)
    registration_intent_id: UUID
    tenant_id: UUID
    store_id: UUID
    initial_admin_user_id: UUID
    initial_role: PlatformRole = PlatformRole.TENANT_ADMIN
    normalized_email: str = Field(min_length=3, max_length=254)
    identity_issuer: str = Field(min_length=1, max_length=200)
    identity_subject_ref: str = Field(min_length=8, max_length=256)
    identity_evidence_ref: str = Field(min_length=8, max_length=500)
    authorization_ref: str = Field(min_length=8, max_length=500)
    subscription_tier: SubscriptionTier
    requested_at: AwareDateTime
    authorized_at: AwareDateTime

    @field_validator("normalized_email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        return normalize_email(value)

    @model_validator(mode="after")
    def validate_server_owned_boundaries(self) -> TenantProvisioningCommand:
        if self.store_id != self.tenant_id:
            raise ValueError("v1 provisioning requires one store profile per tenant")
        if self.initial_role != PlatformRole.TENANT_ADMIN:
            raise ValueError("initial tenant membership must use TENANT_ADMIN")
        return self


class TenantInvitation(VersionedContract):
    invitation_id: UUID = Field(default_factory=uuid4)
    tenant_id: UUID
    invited_email: str = Field(min_length=3, max_length=254)
    assigned_role: PlatformRole
    invited_by_user_id: UUID
    created_at: AwareDateTime
    expires_at: AwareDateTime
    state: InvitationState = InvitationState.PENDING

    @field_validator("invited_email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        return normalize_email(value)

    @model_validator(mode="after")
    def validate_invitation(self) -> TenantInvitation:
        tenant_roles = {
            PlatformRole.TENANT_VIEWER,
            PlatformRole.TENANT_PURCHASER,
            PlatformRole.TENANT_ADMIN,
        }
        if self.assigned_role not in tenant_roles:
            raise ValueError("invitation role must be a tenant role")
        if self.expires_at <= self.created_at:
            raise ValueError("invitation must expire after created_at")
        if self.state != InvitationState.PENDING:
            raise ValueError("new invitations must begin pending")
        return self


class AcceptedTenantMembership(VersionedContract):
    membership_id: UUID = Field(default_factory=uuid4)
    invitation_id: UUID
    tenant_id: UUID
    user_id: UUID
    role: PlatformRole
    identity_issuer: str = Field(min_length=1, max_length=200)
    identity_subject_ref: str = Field(min_length=8, max_length=256)
    accepted_at: AwareDateTime


def build_tenant_provisioning_command(
    *,
    intent: RegistrationIntent,
    identity: VerifiedIdentityEvidence,
    authorization: ProvisioningAuthorization,
    tenant_id: UUID,
    initial_admin_user_id: UUID,
    now: AwareDateTime,
) -> TenantProvisioningCommand:
    """Build a command only from matching, current, verified and authorized evidence."""
    if intent.state != RegistrationState.PENDING_VERIFICATION:
        raise ValueError("registration intent is not pending verification")
    if now < intent.requested_at or now > intent.expires_at:
        raise ValueError("registration intent is not active")
    if not identity.email_verified:
        raise ValueError("verified email ownership is required")
    if identity.email != intent.email:
        raise ValueError("verified identity email does not match registration intent")
    if identity.verified_at > now:
        raise ValueError("identity verification timestamp cannot be in the future")
    if authorization.authorized_at < intent.requested_at:
        raise ValueError("provisioning authorization predates the registration intent")
    if now < authorization.authorized_at or now > authorization.expires_at:
        raise ValueError("provisioning authorization is not active")
    return TenantProvisioningCommand(
        registration_intent_id=intent.registration_intent_id,
        tenant_id=tenant_id,
        store_id=tenant_id,
        initial_admin_user_id=initial_admin_user_id,
        normalized_email=intent.email,
        identity_issuer=identity.issuer,
        identity_subject_ref=identity.subject_ref,
        identity_evidence_ref=identity.evidence_ref,
        authorization_ref=authorization.authorization_ref,
        subscription_tier=authorization.subscription_tier,
        requested_at=intent.requested_at,
        authorized_at=authorization.authorized_at,
    )


def create_tenant_invitation(
    *,
    authenticated_tenant_id: UUID,
    invited_by_user_id: UUID,
    inviter_role: PlatformRole,
    invited_email: str,
    assigned_role: PlatformRole,
    created_at: AwareDateTime,
    expires_at: AwareDateTime,
) -> TenantInvitation:
    """Create a tenant-scoped invitation only for an authenticated tenant administrator."""
    if inviter_role != PlatformRole.TENANT_ADMIN:
        raise ValueError("only TENANT_ADMIN can create tenant invitations")
    return TenantInvitation(
        tenant_id=authenticated_tenant_id,
        invited_email=invited_email,
        assigned_role=assigned_role,
        invited_by_user_id=invited_by_user_id,
        created_at=created_at,
        expires_at=expires_at,
    )


def accept_tenant_invitation(
    *,
    invitation: TenantInvitation,
    identity: VerifiedIdentityEvidence,
    accepted_user_id: UUID,
    now: AwareDateTime,
) -> AcceptedTenantMembership:
    """Accept a current invitation only for the verified invited identity."""
    if invitation.state != InvitationState.PENDING:
        raise ValueError("invitation is not pending")
    if now < invitation.created_at or now > invitation.expires_at:
        raise ValueError("invitation is not active")
    if not identity.email_verified or identity.email != invitation.invited_email:
        raise ValueError("verified identity does not match invitation")
    if identity.verified_at > now:
        raise ValueError("identity verification timestamp cannot be in the future")
    return AcceptedTenantMembership(
        invitation_id=invitation.invitation_id,
        tenant_id=invitation.tenant_id,
        user_id=accepted_user_id,
        role=invitation.assigned_role,
        identity_issuer=identity.issuer,
        identity_subject_ref=identity.subject_ref,
        accepted_at=now,
    )


__all__ = [
    "AcceptedTenantMembership",
    "InvitationState",
    "ProvisioningAuthorization",
    "RegistrationIntent",
    "RegistrationState",
    "TenantInvitation",
    "TenantProvisioningCommand",
    "VerifiedIdentityEvidence",
    "accept_tenant_invitation",
    "build_tenant_provisioning_command",
    "create_tenant_invitation",
    "normalize_email",
]
