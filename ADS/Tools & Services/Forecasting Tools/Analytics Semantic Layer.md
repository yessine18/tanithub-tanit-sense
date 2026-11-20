---
tags: [ads/tool, ads/domain/analytics, ads/agent/explanation-analytics]
cssclasses: [ads-note, ads-orange]
status: CONFIRMED
---

# Analytics Semantic Layer

## Purpose
Keep dashboards, drill-downs, exports, and conversational answers aligned to the same tenant-safe metric definitions.

## Contract
Units, time range, filters, source, freshness, baseline, adjustment, uncertainty, evidence references, and empty/partial states.

## Output
Consistent chart-ready data and grounded conversational slices with provenance.

## Used by
[[Explanation & Conversational Analytics Agent]], [[AI Cart & Approval Agent]]

## Starts when
A chart, KPI, export, drill-down, or conversational answer requests data.

**Example:** Dashboard and AI both request Barsha, beverages, and the next seven days.

## Receives
- Tenant/store scope, metric, units, date range, filters, source, freshness, forecast version, and uncertainty requirements.

## Main action
- Applies the same metric definitions and tenant-safe filters for every consumer.
- Attaches provenance, timestamps, and empty/partial-data states.

## Returns
One consistent data slice used by dashboard, export, and conversational AI.

## Next node
Chart rendering, export generation, or [[Explanation & Conversational Analytics Agent]].

## Does not
- It does not generate forecasts or narrative explanations.
- It does not allow a chart and AI answer to use different definitions silently.
