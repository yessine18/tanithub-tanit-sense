# TanitHub × Tanit-Sense operating summary

Read [AGENTS.md](AGENTS.md) and accepted ADRs before changing the project.

1. Tanit-Sense consumes approved BI forecast results and TanitHub-owned platform signals. Its ML pipeline has no direct ERP dependency.
2. Deterministic ML and business logic own all numerical predictions, confidence intervals, feature attribution values, constraints, quantities, and prices.
3. The LLM provides contextual reasoning, conversational analytics, edge-case synthesis, and human-readable explanations from verified evidence.
4. Every forecast and recommendation must expose provenance, freshness, important drivers, anomaly flags, uncertainty, and limitations.
5. Store profiles and preferences personalize decisions and UX. They are constraints and context, not observed demand.
6. New stores use an explicit cold-start state with wider uncertainty. Never claim perfect precision.
7. Analytics must be interactive, accessible, tenant-scoped, and designed for store-manager decisions.
8. Alerts must be prioritized, deduplicated, grouped, suppressible, acknowledged, and audited.
9. Replenishment carts may be AI-assisted and pre-filled, but every purchase requires explicit authenticated human approval.
10. PostgreSQL RLS, IDOR protection, prompt-injection defense, durable idempotency, OVHcloud and DGX separation, and graceful LLM fallback remain mandatory.

ADR-0008, ADR-0009, and ADR-0010 supersede conflicting earlier forecasting, intake, analytics, and cart assumptions.
