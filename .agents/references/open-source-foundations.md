# Open-source foundations for the architecture pivot

> **Status:** Evaluated references for agent guidance  
> **Dependency status:** No runtime package is approved or installed by this document. Application dependencies require a separate implementation decision, license review, security review, and ADR when consequential.

## Reusable agent-skill guidance

| Source | Integrated guidance | Project use |
|---|---|---|
| [OpenAI build-dashboard skill](https://github.com/openai/plugins/blob/main/plugins/data-analytics/skills/build-dashboard/SKILL.md) | Define the decision, audience, metric semantics, filters, states, and delivery checks before choosing charts. | `tanit-sense-ai-cart-analytics-ux` |
| [OpenAI visualize-data skill](https://github.com/openai/plugins/blob/main/plugins/data-analytics/skills/visualize-data/SKILL.md) | Treat charts as evidence, include units and scope, avoid color-only encoding, and verify readability. | `tanit-sense-ai-cart-analytics-ux` and XAI visuals |
| [OpenAI frontend-app-builder skill](https://github.com/openai/plugins/blob/main/plugins/build-web-apps/skills/frontend-app-builder/SKILL.md) | Establish a coherent interaction and visual specification, responsive behavior, real states, and browser verification. | Store-manager analytics and cart experience |
| [OpenAI testing-data-visualizations skill](https://github.com/openai/plugins/blob/main/plugins/build-web-data-visualization/skills/testing-data-visualizations/SKILL.md) | Add semantic fixtures, visual regression, responsive checks, and export verification for critical visualizations. | QA handoff for analytics and XAI |

The project skills adapt the decision principles above to TanitHub. They do not copy those skills wholesale and do not authorize unrelated frontend implementation.

## Candidate open-source frameworks

| Framework | Role in the target architecture | Adoption state |
|---|---|---|
| [SHAP](https://github.com/shap/shap) | Deterministic local and global feature attribution for compatible platform models. | `[PROPOSED]` pending compatibility with the selected hybrid model and BI attribution contract |
| [Evidently](https://github.com/evidentlyai/evidently) | ML and LLM evaluation, data or prediction drift, quality tests, and monitoring snapshots. | `[PROPOSED]` pending deployment and data-volume review |
| [LangGraph](https://github.com/langchain-ai/langgraph) | Resilient typed orchestration for deterministic and bounded LLM nodes. | `[CONFIRMED]` existing project framework |
| [Apache ECharts](https://github.com/apache/echarts) | Interactive browser charts for uncertainty, drivers, anomalies, and drill-down. | `[PROPOSED]` for the TanitHub embedded analytics surface |
| [Apache Superset](https://superset.apache.org/docs/intro/) | Reference architecture for modern BI exploration, filters, drill-down, and dashboard composition. | `[REFERENCE]` experience benchmark, not an approved embedded product dependency |
| [Carbon Design System](https://www.carbondesignsystem.com/getting-started/about-carbon) | Accessible enterprise interaction and data-visualization patterns. | `[REFERENCE]` design guidance, with TanitHub branding retained |
| [Prometheus Alertmanager](https://prometheus.io/docs/alerting/latest/alertmanager/) | Grouping, deduplication, routing, inhibition, and silencing patterns. | `[REFERENCE]` for alert semantics. Business alerts still require tenant-aware application state |

## Selection rules

1. Prefer interoperable contracts over framework-specific payloads.
2. Keep numerical calculations and attribution generation outside the LLM.
3. Do not expose tenant data to hosted services without an approved security and data-processing review.
4. Record framework version, license, model compatibility, operational cost, and exit strategy before adoption.
5. Use Superset, Carbon, and Alertmanager as pattern sources when direct embedding would conflict with TanitHub UX or tenant requirements.
