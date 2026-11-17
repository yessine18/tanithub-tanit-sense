# ADR-0004: Strict Separation of Statistical Core from LLM Inference

## Status
**ACCEPTED** [CONFIRMED INVARIANT] (INV-01)

## Context
Generative Large Language Models (LLMs) are probabilistic token-prediction engines prone to hallucination, numerical inaccuracy, and non-deterministic mathematical outputs. Allowing LLMs to compute forecasts, order quantities, or pricing discounts introduces catastrophic commercial and financial risks.

## Decision
All numerical calculations—including time-series demand forecasting, Syntetos-Boylan classification, safety stock ($SS$), reorder points ($ROP$), MOQ compliance, and volume discount tier optimizations—execute strictly in deterministic Python and PostgreSQL. **LLMs NEVER compute numerical forecasts.** The role of the LLM is strictly confined to context synthesis, anomaly explanation, and drafting human-readable narrative rationales based on verified numbers.

## Consequences
### Positive
- 100% mathematical reproducibility and verifiable auditability.
- Zero risk of hallucinated procurement figures or order quantities.
- Complete operational resilience: core replenishment runs even if LLM nodes are offline.
### Negative / Trade-offs
- Prompts must be strictly structured and populated with pre-calculated numbers.
