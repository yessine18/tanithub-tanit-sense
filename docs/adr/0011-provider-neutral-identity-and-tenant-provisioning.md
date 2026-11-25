# ADR-0011 — Provider-Neutral Identity and Tenant Provisioning Boundary

## Status

**ACCEPTED** `[CONFIRMED]` on 2026-11-25

## Context

Step 17 persists a profile only after a trusted tenant identity already exists. Public registration,
email verification, tenant creation, first-admin assignment, invitations, credential recovery, and
identity-provider ownership are still undefined. Implementing a signup endpoint before those
boundaries are agreed would create account-takeover, privilege-escalation, duplicate-tenant, and
cross-tenant risks.

## Proposed decision

1. An external identity service owns credentials, password or passkey policy, MFA, recovery, email
   verification, token signing, and session security.
2. TanitHub owns application tenants, store profiles, memberships, subscription assignments, roles,
   invitations, provisioning policy, and audit history.
3. Tanit-Sense consumes only verified identity claims and opaque evidence references. It never
   stores provider access tokens, passwords, recovery secrets, or verification codes.
4. Public registration records an expiring intent only. It cannot choose a tenant ID, store ID,
   subscription tier, application role, lifecycle state, or provisioning approval.
5. Tenant provisioning requires matching verified identity evidence plus a separate, current
   provisioning authorization.
6. Version 1 provisions one retailer-store profile per tenant. The initial verified member receives
   `TENANT_ADMIN` only through the trusted provisioning command.
7. Subsequent memberships require a tenant-admin invitation, a tenant role, matching verified
   identity, expiry checks, single-use enforcement, and audit storage.
8. LLMs have no role in verification, authorization, tenant creation, invitations, or role grants.

## Alternatives considered

### Store passwords directly in Tanit-Sense

Rejected as a proposed direction because it expands credential, recovery, MFA, breach-response, and
compliance responsibilities without a confirmed business need.

### Select a specific identity vendor now

Deferred. Provider choice, hosting, cost, regional requirements, SSO, MFA, and TanitHub compatibility
remain `[OPEN]`.

### Keep browser-only simulated login

Useful for the current POC but insufficient for tenant provisioning or persistent profile access.

## Consequences

### Positive

- The POC can advance through stable provider-neutral contracts.
- Public input cannot self-assign privileged identifiers or roles.
- Identity-provider replacement remains possible without changing domain contracts.

### Trade-offs and open work

- No real signup works until a provider and token-validation contract are approved.
- Registration abuse controls, consent retention, duplicate-store review, invitation storage,
  revocation, and audit retention still require policies.
- Organization-to-multiple-store membership is not represented by the proposed v1 boundary.
