---
tags: [ads/tool, ads/domain/llm, ads/agent/explanation-analytics, ads/runtime/dgx]
cssclasses: [ads-note, ads-orange]
status: CONFIRMED
---

# Bounded LLM Explanation

## Purpose
Generate plain-language explanations from typed, verified evidence on DGX Spark.

## Inputs
Precomputed forecast values, XAI drivers, evidence references, constraints, anomaly flags, filters, freshness, and limitations.

## Guardrails
Structured output, tenant-safe context, prompt-injection filtering, no tool authority, no numerical invention, and no purchasing permission.

## Fallback
If DGX is unavailable, use deterministic template narration while keeping the core decision flow available.

## Used by
[[Explanation & Conversational Analytics Agent]]

## Starts when
Verified technical evidence needs a plain-language explanation or answer.

**Example:** Explain why a recommendation rose from 18 to 24 units without recalculating either value.

## Receives
- Precomputed numbers, drivers, filters, dates, constraints, warnings, and evidence references only.

## Main action
- Generates structured text grounded in the supplied facts.
- Checks output format and preserves every numerical value.

## Returns
Evidence-linked explanation, or deterministic template text if DGX is unavailable/invalid.

## Next node
Dashboard, alert, or cart presentation.

## Does not
- No calculations, permission decisions, alert scoring, constraint checks, or purchasing actions.
- It does not use hidden cross-store context.
