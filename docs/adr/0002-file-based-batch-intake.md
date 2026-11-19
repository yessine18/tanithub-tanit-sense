# ADR-0002: File-Based Batch Intake over Streaming Message Brokers

## Status
**DEPRECATED** [DEPRECATED]

Superseded by [ADR-0008](0008-decoupled-hybrid-forecasting-inputs.md). File-based intake remains supported for approved TanitHub exports, but POS and direct ERP manifests are no longer required inputs to the Tanit-Sense forecasting pipeline.

## Context
Retail POS sales and stock snapshots in Tunisian commerce are naturally batched on a daily or shift-close schedule. Setting up real-time distributed streaming platforms (Kafka, RabbitMQ, Flink) introduces high infrastructure maintenance costs, operational fragility, and complex partition rebalancing without corresponding business benefit.

## Decision
We adopt a lean **File-Based Batch Ingestion Architecture** driven by 4 canonical CSV manifests (`sales_daily.csv`, `inventory_snapshot.csv`, `external_signals.csv`, `supplier_catalog.csv`). Files are dropped into `data/intake/`, validated by cryptographic SHA-256 watermarks, parsed via Pydantic, and ingested in atomic database transactions.

## Consequences
### Positive
- Exceptional operational simplicity and zero message broker infrastructure costs.
- Trivial historical replay: re-running ingestion simply requires reprocessing archive files.
- Resilient to network disconnects: stores can upload daily batches when connectivity is restored.
### Negative / Trade-offs
- Near real-time intra-day streaming is not supported in v1. (Acceptable: retail store replenishment is fundamentally a daily/weekly operational cycle).
