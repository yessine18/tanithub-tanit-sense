# Step 4 - Store-Manager UX States

> **Status:** `[CONFIRMED]` accepted 2026-11-23  
> **Date:** 2026-11-23  
> **Scope:** POC simulation UX only; no live BI, AI, database, or purchasing integration

## Purpose

Let a store manager experience every governed forecast state and immediately understand the evidence source, uncertainty, limitation, cart availability, and required action.

## Implemented behavior

- A visible scenario switch exposes all six controlled Step 3 cases.
- The active state, quantitative source, and cart policy remain visible above every dashboard page.
- `READY` and governed `COLD_START` scenarios allow a simulated proposal that still requires line review and explicit final approval.
- `STALE`, `CONFLICTING_EVIDENCE`, and `INSUFFICIENT_EVIDENCE` show their limitations, remove proposed quantities, and disable final approval.
- Forecast views show the interval, source, limitations, contributions, confidence, and plain-language explanation.
- Evidence views identify the selected controlled fixture and deterministic cart gate.
- Blocked conditions generate a visible high-priority evidence alert.

## Human-control rules

- A cart is always labelled as a simulation proposal.
- Managers must accept, override, or reject every active line before final approval.
- Blocked evidence states cannot open the approval modal.
- No real order, external AI call, or external system contact occurs.

## Validation

- All scenario identifiers are checked against the versioned Step 3 dataset.
- Dashboard tests verify scenario controls and approval blocking.
- JavaScript syntax is checked with Node.js.
- Ready and blocked states were visually and interactively checked in the local browser.

## Acceptance criteria

- Managers can distinguish every forecast state without relying on color alone.
- Source, limitations, and cart policy are always explicit.
- Unsafe states cannot create or approve simulated quantities.
- Existing store selection, onboarding, alerts, explanations, and cart editing remain available.
