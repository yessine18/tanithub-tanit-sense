---
tags: [ads/tool, ads/domain/data, ads/agent/orchestrator, ads/agent/store-decision]
cssclasses: [ads-note, ads-blue]
status: CONFIRMED
---

# Store Agent Context Builder

## Role
Builds the safe, current context used by one logical store-agent instance.

## Starts when
The orchestrator selects a store for a request or scheduled run.

- A manager authenticates into a store.
- Store preferences or constraints change.
- A scheduled store workflow starts.

**Example:** Selecting Barsha loads the Barsha profile and permissions into the workflow state.

## Receives
- Verified tenant, store, user, and role identifiers.
- Store profile, preferences, constraints, notification choices, and approved memory fields.
- Request type and evidence references.

## Main action
- Loads only current tenant-scoped values.
- Separates facts, preferences, constraints, and observed signals.
- Creates a versioned context snapshot for the workflow.

## Returns
A typed store-agent context with source, timestamps, profile version, and permission scope.

**Example:** `{store: Barsha, risk: conservative, delivery: weekly, role: purchaser}` as governed fields—not free-form hidden memory.

## Next node
[[Store Decision Agent Template]], then evidence, market, forecast, explanation, alert, or cart nodes.

## Does not
- It does not create a new codebase or model per store.
- It does not load another tenant's raw context.
- It does not convert manager preferences into demand observations.
