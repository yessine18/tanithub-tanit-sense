# ADR-0001: Selection of Modular Monolith Architecture over Microservices

## Status
**ACCEPTED** [CONFIRMED INVARIANT]

## Context
Tanit-Sense is being engineered as the demand-sensing and replenishment intelligence engine for TanitHub, with an initial target scale of 50 to 200 physical stores (Magasins) and up to 100,000 SKUs. A microservice architecture would introduce distributed network latency, serialization overhead, failure cascades, and complex distributed transaction management.

## Decision
We choose a clean **Modular Monolith** architecture in Python 3.11+ / FastAPI. The codebase is organized into explicit domain modules (`api`, `core`, `domain`, `ingestion`, `forecasting`, `agents`, `infrastructure`) with strictly enforced interface boundaries and dependency rules.

## Consequences
### Positive
- Zero network serialization overhead between domain layers.
- Simplified transactional integrity via PostgreSQL ACID guarantees.
- Frictionless local developer setup and unified test execution.
- Fast deployment via a single Docker container.
### Negative / Trade-offs
- Scaling is vertical or multi-worker rather than independent microservice scaling. (Mitigated: Celery workers can be scaled horizontally if batch forecasting workload grows).
