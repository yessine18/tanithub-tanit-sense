# Step 18 - Account and Tenant Provisioning Contract

> **Status:** `[COMPLETED AND ACCEPTED]` on 2026-11-25
> **Date:** 2026-11-25
> **Scope:** Provider-neutral contracts and deterministic validation; no public endpoint or provider

## Purpose

Define the safe boundary that must exist before the simulated signup form can create authenticated
accounts or tenant records.

## Contract flow

`public registration intent`

→ external identity verification evidence

→ separate provisioning-policy authorization

→ trusted tenant/store provisioning command

→ initial tenant-admin membership

→ authenticated profile onboarding from Step 17

Additional users follow:

`tenant-admin invitation → matching verified identity → tenant membership`

## Implemented contracts

- Expiring registration intent with store name, normalized email, consent versions, and country.
- Minimal verified-identity evidence containing issuer, opaque subject, verification time, and
  evidence reference—never credentials or tokens.
- Expiring provisioning authorization with policy version and assigned subscription tier.
- Server-scoped tenant provisioning command with tenant/store IDs and first-admin membership.
- Tenant invitations and accepted memberships with deterministic role and expiry checks.

## Security boundaries

- Public registration cannot supply tenant/store IDs, subscription, roles, lifecycle, or approval.
- Unverified, mismatched, future, expired, or unauthorized evidence is rejected.
- Only `TENANT_ADMIN` may create invitations.
- Invitations may assign only tenant roles, never platform or distributor roles.
- Passwords, passkeys, MFA, recovery, verification codes, provider tokens, rate limits, and sessions
  remain outside this repository until a provider is approved.
- LLMs cannot verify identities, authorize provisioning, or grant roles.

## Architecture status

- ADR-0011 records the provider-neutral identity boundary as `[CONFIRMED]`.
- No vendor, public signup endpoint, database schema, email sender, or token-exchange protocol was
  selected.
- V1 continues to map one retailer store profile to one tenant. Multi-store organizations remain
  `[OPEN]`.

## Validation

- Unknown privileged registration fields are rejected.
- Email identifiers normalize consistently without implying ownership verification.
- Verified email, active intent, and active authorization are all mandatory.
- Non-admin invitation attempts and non-tenant roles are rejected.
- Invitation acceptance requires the matching verified identity and an active window.
- Provisioning artifacts contain no password or access-token fields.

## Open decisions and alerts

- `[OPEN]` Identity provider, hosting region, MFA, recovery, SSO, session, and token-signing policy.
- `[OPEN]` Who or what authorizes tenant creation and subscription assignment.
- `[OPEN]` Duplicate business/store review and approval rules.
- `[OPEN]` Registration rate limits, CAPTCHA/abuse controls, consent retention, and deletion policy.
- `[OPEN]` Invitation expiry duration, revocation, resend, single-use storage, and audit retention.
- `[OPEN]` Organization and multi-store membership model.
- Do not expose a public registration endpoint from these contracts alone.
- Do not connect the POC form to persistent APIs until a secure authentication adapter exists.

## Acceptance criteria

- Registration input cannot self-assign security-sensitive identifiers or privileges.
- Tenant creation requires verified identity and separate provisioning authorization.
- Invitations are tenant-scoped, admin-created, role-bounded, expiring, and identity-matched.
- No credential, provider token, real email, database, or live identity integration is introduced.
