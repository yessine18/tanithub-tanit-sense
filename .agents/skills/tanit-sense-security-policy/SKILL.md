---
name: tanit-sense-security-policy
description: Comprehensive security standards, OWASP mitigations, IDOR prevention, prompt-injection defenses, non-root Docker hardening, and secret management. Activate during code review, security audits, or infrastructure configuration.
color: "#E53935"
tags:
  - skill
  - role/security-engineer
  - role/backend-engineer
  - role/devops-sre-lead
  - role/qa-lead
  - domain/security
---

# Tanit-Sense Security Policy Skill

<span style="display:inline-block; background-color:#E53935; color:#ffffff; padding:2px 10px; border-radius:12px; font-size:0.85em; font-weight:600;">#role/security-engineer</span> <span style="display:inline-block; background-color:#1E88E5; color:#ffffff; padding:2px 10px; border-radius:12px; font-size:0.85em; font-weight:600;">#role/backend-engineer</span> <span style="display:inline-block; background-color:#546E7A; color:#ffffff; padding:2px 10px; border-radius:12px; font-size:0.85em; font-weight:600;">#role/devops-sre-lead</span> <span style="display:inline-block; background-color:#FDD835; color:#000000; padding:2px 10px; border-radius:12px; font-size:0.85em; font-weight:600;">#role/qa-lead</span> <span style="display:inline-block; background-color:#37474F; color:#ffffff; padding:2px 10px; border-radius:12px; font-size:0.85em; font-weight:600;">#domain/security</span>

## 1. Description & Purpose
Enforces the mandatory enterprise security baseline across all components of Tanit-Sense. Protects against multi-tenant data leakage, adversarial prompt injection, supply-chain vulnerabilities, and unauthorized procurement execution.

## 2. Activation Conditions
Activate this skill whenever:
- Writing or reviewing API endpoints, database queries, or external clients.
- Hardening Dockerfiles, Docker Compose configurations, or network policies.
- Designing LLM prompt templates and tool boundaries.
- Configuring secrets management and environment variable handling.

## 3. Prerequisites
- `phase_3_system_architecture_security_mlops_spec.md` Section 5.
- Familiarity with OWASP API Security Top 10 and OWASP Top 10 for LLMs.

## 4. Instructions & Procedures
1. **OWASP API Defense Rules:**
   - **No IDOR:** Never read `store_id` or `tenant_id` from client path or query parameters. Always extract from the verified JWT claims and inject into the DB session:
     ```sql
     SET LOCAL app.current_tenant_id = :jwt_tenant_id;
     ```
   - **No SQLi:** 100% parameterized queries via SQLAlchemy 2.0 ORM. Raw string concatenation in SQL queries is strictly prohibited.
   - **Strict SSRF Control:** Outbound HTTP requests from backend workers are restricted to an explicit domain allowlist (`api.open-meteo.com`, `b2b.tanithub.com`).
2. **LLM & Prompt Injection Hardening:**
   - LLMs are strictly quarantined from execution privileges.
   - Ground prompts exclusively on pre-validated facts provided in structured JSON.
   - Enforce Pydantic schema validation on all LLM outputs before consumption.
   - Never allow LLM outputs to alter mathematical calculations, budget limits, or approval states.
3. **Container & System Hardening:**
   - Run all containers as unprivileged non-root users (`USER appuser:appgroup`, `uid 10001`).
   - Mount application root filesystems as read-only (`read_only: true`).
   - Exclude `.env`, credentials, raw CSV data, and private keys from version control via strict `.gitignore`.

## 5. Standard Workflow
1. Run static application security testing (SAST) via Semgrep/Bandit.
2. Verify dependency vulnerabilities via `pip-audit`.
3. Audit container images with Trivy before deployment.
4. Execute multi-tenant isolation penetration tests in CI.

## 6. Constraints & Invariants
- **INVARIANT:** Zero cross-tenant data spill tolerance.
- **INVARIANT:** LLMs NEVER evaluate or grant user permissions.

## 7. Permissions & Authority Boundaries
- Absolute veto authority over any code introducing insecure patterns or unverified dependencies.

## 8. Expected Outputs & Artifacts
- Security test suites (`tests/test_security_rls.py`, `tests/test_prompt_injection.py`).
- Hardened Dockerfiles and CI security scan workflows.

## 9. Validation Checklist
- [ ] Is PostgreSQL RLS active on every tenant-scoped table?
- [ ] Are all containers configured to run as non-root users?
- [ ] Are all external secrets injected via environment variables and excluded from Git?

## 10. Version & Maintenance Information
- **Version:** 1.0.0
- **Author:** Security Architect
- **Status:** CONFIRMED

## 11. Associated Agent Profiles
- [Security & Compliance Engineer](../../profiles/security_engineer.md) — Threat modeling, SAST audits, PostgreSQL RLS policies, and prompt-injection defense.
- [Backend & API Engineer](../../profiles/backend_engineer.md) — Multi-tenant API security, token verification, and IDOR prevention.
- [DevOps & Site Reliability Engineer (SRE)](../../profiles/devops_sre_lead.md) — Container hardening (`USER appuser`), network isolation, and secret management.
- [QA & Quality Engineering Lead](../../profiles/qa_lead.md) — Automated security test suites, dependency vulnerability checks, and RLS penetration tests.

## 12. Related Skills
- [tanithub-actor-role-permissions](../tanithub-actor-role-permissions/SKILL.md) — Multi-tenant actor permissions and PostgreSQL RLS tenant context setting.
- [tanit-sense-deployment-operations](../tanit-sense-deployment-operations/SKILL.md) — Infrastructure security, non-root Docker execution, and WireGuard VPN encryption.
