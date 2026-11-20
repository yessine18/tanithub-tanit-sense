---
tags: [ads/architecture]
cssclasses: [ads-note, ads-indigo]
status: CONFIRMED
---

# Graph View Guide

## Color legend

| Color family | Meaning |
|---|---|
| Purple | Orchestration and architecture |
| Blue | Store Decision Agent template and per-store context |
| Teal | Evidence intake and data validation |
| Violet | Cross-store intelligence and peer comparisons |
| Orange / red | Market intelligence, hybrid forecasting, and XAI |
| Cyan | DGX-hosted explanation and conversational analytics |
| Pink | Alerts and automation |
| Green | Cart, human approval, and purchasing boundary |
| Gray | Audit, monitoring, and shared infrastructure |

## Agent-focused graph searches

| Agent | Search query |
|---|---|
| Orchestrator | `tag:#ads/agent/orchestrator` |
| Store decision template | `tag:#ads/agent/store-decision` |
| Evidence intake | `tag:#ads/agent/evidence-intake` |
| Market intelligence | `tag:#ads/agent/market-intelligence` |
| Cross-store intelligence | `tag:#ads/agent/cross-store` |
| Forecast and XAI | `tag:#ads/agent/hybrid-forecast-xai` |
| Explanation and analytics | `tag:#ads/agent/explanation-analytics` |
| Alert automation | `tag:#ads/agent/alert-automation` |
| Cart and approval | `tag:#ads/agent/cart-approval` |

Open an agent's local graph at depth 1 to see its canonical tools. Use depth 2 to reveal upstream evidence and downstream human-action dependencies. Keep tags and arrows enabled, and hide unresolved links when reviewing completeness.

The [[Store Decision Agent Template]] appears once in the knowledge graph because it is one reusable design. At runtime, the orchestrator loads a separate tenant-scoped context instance for each store.
