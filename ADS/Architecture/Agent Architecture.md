---
tags: [ads/architecture]
cssclasses: [ads-note, ads-indigo]
status: CONFIRMED
---

# Agent Architecture

## Runtime topology

```mermaid
flowchart TB
  subgraph OVH[OVHcloud — always available]
    API[Authenticated API + PostgreSQL RLS]
    O[Global Orchestrator Agent]
    S[Store Decision Agent instance]
    I[Evidence Intake Agent]
    M[Market Intelligence Agent]
    X[Cross-Store Intelligence Agent]
    F[Hybrid Forecast & XAI Agent]
    A[Alert Automation Agent]
    C[AI Cart & Approval Agent]
    DB[(PostgreSQL + audit)]
    API --> O
    O --> S
    S --> I
    S --> M
    S -. approved peer request .-> X
    I --> F
    M --> F
    X --> F
    F --> A
    A --> C
    S & I & X & F & A & C --> DB
  end
  subgraph DGX[DGX Spark — optional reasoning]
    E[Explanation & Conversational Analytics Agent]
    LLM[vLLM / private model]
    E --> LLM
  end
  F -- verified typed facts via WireGuard --> E
  E -- grounded narrative --> A
  E -. unavailable .-> T[Deterministic template narrative]
  C --> H((Authenticated Store Manager))
  H -- approve / edit / reject --> C
```

## Communication rules
- Every call carries authenticated tenant context and trace identifiers.
- The orchestrator selects one logical [[Store Decision Agent Template]] instance for the verified store.
- Store context is a versioned governed snapshot, not copied code or unrestricted LLM memory.
- [[Cross-Store Intelligence Agent]] receives approved aggregate/anonymized cohorts only; raw cross-tenant access remains prohibited.
- Agents communicate through typed contracts, not unrestricted shared memory.
- Deterministic services calculate numbers; the LLM receives only verified facts.
- DGX failure never blocks analytics, alerts, constraints, or cart review.
- The final write boundary is [[Authenticated Approval & Draft PO]].

## Ownership layers

| Layer | Runtime owner | Core output |
|---|---|---|
| Store scope | [[Global Orchestrator Agent]], [[Store Decision Agent Template]] | Correct tenant/store context and preferences |
| Evidence | [[Evidence Intake Agent]], [[Market Intelligence Agent]] | Validated, versioned evidence bundle |
| Peer context | [[Cross-Store Intelligence Agent]] | Privacy-safe cohort benchmark and limitations |
| Quantitative decision | [[Hybrid Forecast & XAI Agent]] | Forecast, interval, XAI, constraints |
| Generative context | [[Explanation & Conversational Analytics Agent]] | Grounded explanation |
| Action prioritization | [[Alert Automation Agent]] | Qualified alert/task |
| Human decision | [[AI Cart & Approval Agent]] | Audited approval or override |
