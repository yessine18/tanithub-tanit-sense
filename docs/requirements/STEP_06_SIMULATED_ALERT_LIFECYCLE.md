# Step 6 - Simulated Alert Lifecycle

> **Status:** `[IMPLEMENTED]` pending owner feedback  
> **Date:** 2026-11-23  
> **Scope:** Deterministic alert contracts and browser-session UX simulation

## Purpose

Show store managers fewer, clearer alerts while preserving lifecycle history and preventing alert fatigue.

## Implemented lifecycle

`DETECTED` → `QUALIFIED` → `DELIVERED`

Manager actions can move delivered alerts to:

- `ACKNOWLEDGED`: the manager has seen and understood the alert.
- `SNOOZED`: delivery is suppressed for 24 simulated hours; the condition is not deleted.
- `RESOLVED`: the manager considers the condition handled.
- `DELIVERED`: a snoozed alert can be resumed.

System-controlled expiry is also supported. Resolved and expired alerts are terminal.

## Noise controls

- Deduplication is tenant/store scoped and uses stable keys.
- Repeated events are grouped into one alert with an occurrence count.
- Priority is calculated deterministically from severity, confidence, and actionability.
- Non-actionable or weak signals can remain analytics-only.
- Every transition appends an audit event with state, time, actor, and note.

## POC experience

- Filters cover all, action-required, snoozed, and resolved alerts.
- Each card shows priority, lifecycle, grouped occurrences, recommended action, and audit history.
- Managers can acknowledge, snooze, resume, or resolve allowed states.
- Alert actions remain temporary browser-session simulations and never approve purchases.

## Validation

- Tests reject invalid transitions and manager actions without an actor.
- Snoozing requires a future resume time.
- Deduplication keeps tenant boundaries intact.
- Lifecycle audit history and deterministic priority are tested.

## Acceptance criteria

- Snoozed alerts remain visible and recoverable.
- Duplicate events do not create duplicate manager tasks.
- Resolved alerts leave the action-required count.
- Alerts cannot change forecast quantities or purchasing authority.
