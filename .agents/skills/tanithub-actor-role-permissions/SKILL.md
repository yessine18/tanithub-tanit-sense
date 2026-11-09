---
name: tanithub-actor-role-permissions
description: Authoritative reference and validation engine for TanitHub actor roles, subscription tiers (Starter, Premium, Premium Tanithub), and PostgreSQL Row-Level Security (RLS) enforcement. Activate when handling authentication, authorization, or multi-tenancy.
color: "#1E88E5"
tags:
  - skill
  - role/backend-engineer
  - role/security-engineer
  - domain/security
---

# TanitHub Actor, Role & Permissions Skill

<span style="display:inline-block; background-color:#1E88E5; color:#ffffff; padding:2px 10px; border-radius:12px; font-size:0.85em; font-weight:600;">#role/backend-engineer</span> <span style="display:inline-block; background-color:#E53935; color:#ffffff; padding:2px 10px; border-radius:12px; font-size:0.85em; font-weight:600;">#role/security-engineer</span> <span style="display:inline-block; background-color:#37474F; color:#ffffff; padding:2px 10px; border-radius:12px; font-size:0.85em; font-weight:600;">#domain/security</span>

## 1. Description & Purpose
Defines the authoritative role-based access control (RBAC) and tenant isolation rules for the TanitHub × Tanit-Sense ecosystem. Enforces that authorization is deterministic and never delegated to LLM decision-making.

## 2. Activation Conditions
Activate this skill whenever:
- Implementing or modifying FastAPI security middleware, JWT validation, or dependency injection.
- Defining PostgreSQL Row-Level Security (RLS) policies or migration scripts.
- Checking user permissions for approving purchase orders, adjusting quantities, or ingesting store data.
- Enforcing subscription tier boundaries (Starter vs. Premium vs. Premium Tanithub).

## 3. Prerequisites
- `phase_3_system_architecture_security_mlops_spec.md` Section 5.
- Familiarity with PostgreSQL 16 `ROW LEVEL SECURITY` and `SET LOCAL app.current_tenant_id`.

## 4. Instructions & Procedures
1. **Multi-Tenancy Enforcement:**
   - Every database query must execute within an active transaction with `app.current_tenant_id` set to the verified JWT store UUID.
   - Never allow client payloads to provide the `tenant_id` directly for query filtering.
2. **Deterministic Role Verification:**
   - `TENANT_PURCHASER`: Can view forecasts, approve draft POs, and adjust order quantities within pack size multiples.
   - `TENANT_VIEWER`: Read-only access to dashboard and forecast charts.
   - `TENANT_ADMIN`: Store profile management, user invitations, and procurement budget configuration.
   - `PLATFORM_ADMIN`: Read-only system-wide health and pipeline monitoring; CANNOT commit store funds or create store POs.
3. **Subscription Boundaries:**
   - **Starter:** No Tanit-Sense access.
   - **Premium:** Standard demand forecasting and dashboard access.
   - **Premium Tanithub:** Full agentic replenishment, WhatsApp/Telegram HITL alerts, multi-signal external fusion.

## 5. Standard Workflow
1. Parse and verify incoming JWT signature and expiration.
2. Extract verified `sub` (user_id), `tenant_id`, and `role`.
3. Open async PostgreSQL session and execute `SET LOCAL app.current_tenant_id = :tenant_id`.
4. Validate action permission deterministically before routing to domain handlers.

## 6. Constraints & Invariants
- **INVARIANT:** LLMs NEVER evaluate or grant user permissions.
- **INVARIANT:** Zero cross-tenant data leakage. Cross-store queries must fail at the SQL engine level.

## 7. Permissions & Authority Boundaries
- Full enforcement over API route access and SQL policy boundaries.

## 8. Expected Outputs & Artifacts
- Security middleware (`api/auth.py`, `api/dependencies.py`).
- RLS migration scripts in `alembic/versions/`.

## 9. Validation Checklist
- [ ] Is PostgreSQL RLS enabled on all tenant-specific tables?
- [ ] Does an unauthenticated or cross-tenant request return HTTP 401/403?
- [ ] Are purchasing actions restricted to `TENANT_PURCHASER` and `TENANT_ADMIN`?

## 10. Version & Maintenance Information
- **Version:** 1.0.0
- **Author:** Security Architect & CTO Lead
- **Status:** CONFIRMED

## 11. Associated Agent Profiles
- [Backend & API Engineer](../../profiles/backend_engineer.md) — FastAPI auth middleware, session tenant context setting, and endpoint permission enforcement.
- [Security & Compliance Engineer](../../profiles/security_engineer.md) — PostgreSQL RLS policy design, threat modeling, and multi-tenant boundary audits.

## 12. Related Skills
- [tanithub-domain-knowledge](../tanithub-domain-knowledge/SKILL.md) — Business actor boundaries (Suppliers, Retailers, Distributors) and subscription packages.
- [tanit-sense-security-policy](../tanit-sense-security-policy/SKILL.md) — Multi-tenant database security, OWASP defenses, and token validation.
