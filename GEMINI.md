# TANITHUB × TANIT-SENSE — AGENT CONSTITUTION & PROJECT GUIDELINES

See the authoritative [AGENTS.md](./AGENTS.md) for the complete operating manual, unbreakable invariants, custom skills catalogue, specialized agent profiles, and 12-gate development lifecycle.

## Core Invariants Summary
1. **Statistical Core Outside LLMs:** Numerical forecasting and replenishment optimization (Prophet, XGBoost, EWMA, Croston, ROP, SS, MOQ, volume discounts) run deterministically in Python. LLMs NEVER compute numbers.
2. **Strict Human-in-the-Loop (HITL):** ZERO automated purchase orders. A store manager must explicitly validate every recommendation.
3. **Multi-Tenancy via PostgreSQL RLS:** Database-enforced tenant isolation via `SET LOCAL app.current_tenant_id`.
4. **Degrade Gracefully:** Stale required data blocks forecasting; missing optional signals are neutralized.
5. **Stockout Awareness:** Latent demand dé-censuration (Poisson imputation) during stockouts; sales != demand.
6. **v1 Scope:** Retailer Magasins (50-200 physical stores); wholesale distributor forecasting deferred.
7. **Hardware Separation:** OVHcloud CPU server (backend/ML) + DGX Spark (AI inference) via WireGuard VPN.
8. **Strict Idempotency:** SHA-256 Redis locks on all B2B order creation actions.
