---
name: tanit-sense-deployment-operations
description: Production operations, Docker Compose deployment, OVHcloud maintenance, WireGuard VPN configuration, database backup/restoration (RPO 24h, RTO 2h), and incident runbooks. Activate during deployment or operations tasks.
color: "#546E7A"
tags:
  - skill
  - role/devops-sre-lead
  - domain/operations
---

# Tanit-Sense Deployment & Operations Skill

<span style="display:inline-block; background-color:#546E7A; color:#ffffff; padding:2px 10px; border-radius:12px; font-size:0.85em; font-weight:600;">#role/devops-sre-lead</span> <span style="display:inline-block; background-color:#37474F; color:#ffffff; padding:2px 10px; border-radius:12px; font-size:0.85em; font-weight:600;">#domain/operations</span>

## 1. Description & Purpose
Guides the deployment, infrastructure provisioning, container orchestration, backup automation, and disaster recovery procedures for the TanitHub × Tanit-Sense production environment across OVHcloud and NVIDIA DGX Spark.

## 2. Activation Conditions
Activate this skill whenever:
- Writing or testing Dockerfiles, `docker-compose.yml`, or environment templates.
- Configuring host networking, WireGuard site-to-site VPN, or reverse proxy settings.
- Executing database backup, WAL archiving, or disaster recovery drills.
- Investigating production incidents, latency spikes, or container health check failures.

## 3. Prerequisites
- `phase_3_system_architecture_security_mlops_spec.md` Section 4 & Section 9.
- Access to Docker CLI, Docker Compose v2, and Ubuntu 24.04 server administration.

## 4. Instructions & Procedures
1. **Docker Compose Environment Hardening:**
   - Always run multi-container topologies using explicit internal bridge networks (`frontend_net`, `backend_net`, `db_net`).
   - Do NOT expose PostgreSQL (5432) or Redis (6379) to the public internet. Bind exclusively to `127.0.0.1` or internal Docker networks.
   - Enforce health checks on all critical containers (`db`, `redis`, `app`).
2. **WireGuard VPN Setup (OVHcloud ↔ DGX Spark):**
   - Host interface: `wg0` subnet `10.100.0.0/24`.
   - OVHcloud IP: `10.100.0.1/24`; DGX Spark IP: `10.100.0.2/24`.
   - Port 51820 UDP allowed strictly between the two public static server IPs.
3. **Disaster Recovery (RPO $\le 24\text{h}$, RTO $\le 2\text{h}$):**
   - Execute daily automated `pg_dump` backups at 02:00 UTC, encrypted with GPG and uploaded to offsite S3-compatible cold storage.
   - Maintain continuous PostgreSQL WAL archiving via WAL-G.
   - Test restoration quarterly by launching an ephemeral PostgreSQL container and restoring from the latest snapshot.
4. **Secret Management:**
   - Production secrets are injected exclusively via environment variables (`.env.production` managed via Ansible/Vault).
   - `.env` files are strictly excluded from version control.

## 5. Standard Workflow
1. Verify system prerequisites: Docker CE 27+, Docker Compose v2, WireGuard active.
2. Build and scan images: `docker compose build` $\rightarrow$ `trivy image`.
3. Launch stack in detached mode: `docker compose up -d`.
4. Run health checks: verify all containers transition to `healthy`.
5. Run smoke tests: test database connectivity, ingestion intake, and mock B2B endpoints.

## 6. Constraints & Invariants
- **INVARIANT:** No database or cache ports exposed publicly.
- **INVARIANT:** A backup is not valid until its restoration has been tested.

## 7. Permissions & Authority Boundaries
- Controls deployment scripts, container definitions, and backup automation. Production deployment requires explicit owner sign-off.

## 8. Expected Outputs & Artifacts
- Production Docker Compose files (`docker/docker-compose.prod.yml`).
- Backup and restoration shell scripts (`scripts/backup_db.sh`, `scripts/restore_db.sh`).
- Incident response runbooks (`docs/runbooks/`).

## 9. Validation Checklist
- [ ] Are all database and cache ports bound only to internal Docker networks?
- [ ] Is WireGuard site-to-site VPN encrypted and functional?
- [ ] Does the backup restoration script restore database state within 2 hours (RTO)?

## 10. Version & Maintenance Information
- **Version:** 1.0.0
- **Author:** DevOps / SRE Lead
- **Status:** CONFIRMED

## 11. Associated Agent Profiles
- [DevOps & Site Reliability Engineer (SRE)](../../profiles/devops_sre_lead.md) — Multi-stage Dockerfiles, Docker Compose, WireGuard VPN, Prometheus/Grafana alerts, and disaster recovery.

## 12. Related Skills
- [tanit-sense-security-policy](../tanit-sense-security-policy/SKILL.md) — Container hardening, non-root execution (`appuser`), and secret isolation.
- [tanit-sense-project-context](../tanit-sense-project-context/SKILL.md) — Hardware topology (OVHcloud CPU server + NVIDIA DGX Spark GPU server).
