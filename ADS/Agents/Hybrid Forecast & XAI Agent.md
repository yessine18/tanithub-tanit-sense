---
tags: [ads/agent, ads/agent/hybrid-forecast-xai, ads/runtime/ovh]
color: red
cssclasses: [ads-note, ads-red]
status: CONFIRMED
---

# Hybrid Forecast & XAI Agent

## Mission
Produce the deterministic hybrid result, uncertainty, and explanation evidence for one tenant-scoped store–SKU decision.

## Responsibilities
- Treat BI output as a governed baseline, not unquestioned truth.
- Combine it with approved platform signals and qualified market evidence.
- Prevent double counting across BI and platform feature families.
- Produce final quantiles, confidence tier, contribution ledger, anomaly flags, and limitations.
- Evaluate BI baseline and hybrid performance separately when labels exist.
- Route sparse or missing evidence honestly through [[Cold-Start & Evidence Routing]].

## Uses
[[Hybrid Forecast Fusion]], [[Peer Store Benchmarking]], [[XAI & Uncertainty]], [[Cold-Start & Evidence Routing]], [[Operational Constraint Solver]], [[Provenance Audit & Observability]]

## Boundary
All mathematical outputs execute in deterministic code or governed ML. No LLM may produce quantities or attribution values.

## Starts when
A store has a validated evidence bundle and needs a numerical decision.

- BI results and platform context are ready.
- A cold-start/platform-only route has been approved.
- New market or store evidence requires recalculation.

**Example:** Barsha has a BI baseline plus a qualified weather signal and updated delivery constraint.

## Receives
- BI baseline when available.
- Store context, platform signals, approved peer features, and market features.
- Model/rule versions and operational constraints.
- Quality, freshness, overlap, and cold-start states.

## Main action
- Prevents double counting between BI and platform features.
- Runs deterministic fusion or approved platform ML.
- Calculates uncertainty, XAI drivers, anomalies, and feasible quantities.
- Keeps the BI baseline and platform adjustment separately visible.

## Returns
- Final forecast quantiles/range and confidence tier.
- Contribution ledger, positive/negative drivers, anomaly flags, and limitations.
- Cold-start status and constraint-aware quantity proposal.

## Next node
- [[Explanation & Conversational Analytics Agent]] explains verified results.
- [[Alert Automation Agent]] evaluates actionable risks.
- [[AI Cart & Approval Agent]] receives feasible recommendations.

## Does not
- It does not ask an LLM to calculate numbers.
- It does not hide uncertainty or cold-start limitations.
- It does not promise perfect precision or submit purchases.
