---
tags: [ads/agent, ads/agent/cross-store, ads/runtime/ovh]
color: violet
cssclasses: [ads-note, ads-purple]
status: CONFIRMED
---

# Cross-Store Intelligence Agent

## Role
Provides privacy-safe patterns from comparable stores. It is mainly useful for cold-start stores, sparse evidence, regional comparisons, and unusual local behavior.

It receives approved aggregate or anonymized peer features. The store workflow never queries another tenant's raw tables. A separately authorized platform analytics process must publish de-identified cohort artifacts that store agents are allowed to read.

## Starts when
The store workflow needs peer context and policy allows it.

- A new store has little local evidence.
- A store shows an unusual change compared with its cohort.
- The manager requests an approved benchmark.
- The platform evaluates regional or store-type patterns.

**Example:** A new Barsha-format store can use aggregate patterns from similar urban stores without seeing their private records.

## Receives
Only approved peer-comparison inputs.

- Target-store profile and cold-start state.
- Allowed cohort dimensions such as region, store type, catchment, and category.
- Aggregated or anonymized peer metrics with freshness and sample size.
- A platform-approved cohort artifact, not live raw cross-tenant rows.
- Tenant, role, purpose, and minimum-cohort privacy rules.

**Example:** It may receive the median category pattern for ten similar stores, not the sales file of a named competitor store.

## Main action
Finds useful comparisons and measures how the target differs.

- Selects comparable cohorts through [[Peer Store Benchmarking]].
- Checks cohort size, similarity, freshness, and privacy policy.
- Produces peer ranges, common patterns, and outlier flags.
- Marks weak or non-comparable cohorts as unusable.

**Example:** It reports that the target store's category interest is above its approved peer range, with a low/medium/high relevance label.

## Returns
A governed peer-insight package.

- Cohort definition and sample size.
- Aggregate benchmark or range.
- Similarity and confidence level.
- Outlier direction, limitations, and evidence reference.

**Example:** “Target store is 12% above the peer median for this category; cohort size 14; medium confidence.”

## Next node
Peer insights support store-level decisions but do not replace local evidence.

- [[Store Decision Agent Template]] receives the comparison context.
- [[Hybrid Forecast & XAI Agent]] may use approved numerical peer features.
- [[Explanation & Conversational Analytics Agent]] may explain the comparison.

## Does not
Cross-store access remains strictly controlled.

- It cannot expose another store's raw records or identity without explicit authorization.
- It cannot bypass PostgreSQL RLS.
- It cannot execute live cross-tenant queries from a store-scoped session.
- It cannot use a tiny cohort that creates re-identification risk.
- It cannot copy one store's preferences into another store.
- It cannot turn a peer pattern into a guaranteed forecast.

> [!warning] To validate before implementation
> Minimum cohort size, allowed comparison dimensions, platform aggregation process, and cross-tenant opt-in/opt-out policy require explicit privacy and business approval.
