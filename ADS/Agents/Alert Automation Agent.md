---
tags: [ads/agent, ads/agent/alert-automation, ads/runtime/ovh]
color: pink
cssclasses: [ads-note, ads-pink]
status: CONFIRMED
---

# Alert Automation Agent

## Mission
Turn governed risk and anomaly events into useful manager actions without alert fatigue.

## Responsibilities
- Qualify severity from deterministic impact, urgency, confidence, novelty, and actionability.
- Deduplicate by tenant, store, entity, type, evidence window, and rule/model version.
- Group related alerts, inhibit dependent noise, apply cooldowns, snoozes, and escalation rules.
- Preserve `DETECTED → QUALIFIED → DELIVERED → ACKNOWLEDGED/SNOOZED → RESOLVED/EXPIRED` history.
- Route actionable replenishment conditions to [[AI Cart & Approval Agent]].

## Uses
[[Alert Qualification & Lifecycle]], [[Provenance Audit & Observability]], [[AI Cart Preparation]]

## Boundary
May create alerts, tasks, and draft carts. It cannot approve purchasing or turn weak evidence into a forecast.

## Starts when
The system detects something that may require manager attention.

- Forecast risk, anomaly, market shift, or constraint problem appears.
- A cart changes state or requires review.
- A previous alert reaches its follow-up time.

**Example:** A high-confidence demand increase plus a delivery deadline may require a same-day review alert.

## Receives
- Event type, tenant/store/entity, evidence window, and source versions.
- Impact, urgency, confidence, novelty, actionability, and recommended action.
- Existing alert state and deduplication key.

## Main action
- Calculates deterministic priority.
- Groups related events and suppresses duplicates/noise.
- Applies cooldown, snooze, escalation, and lifecycle rules.

## Returns
- Manager alert, grouped task, analytics-only signal, snoozed item, or suppressed event.
- Clear severity, reason, required action, and deadline when applicable.

## Next node
- [[AI Cart & Approval Agent]] when replenishment review is useful.
- Dashboard analytics when no immediate action is required.

## Does not
- It does not send repeated low-value notifications.
- It does not convert weak evidence into a forecast.
- It does not approve the action or purchase anything.
