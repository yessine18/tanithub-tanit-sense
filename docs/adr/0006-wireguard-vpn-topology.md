# ADR-0006: Hardware Topology Separation & WireGuard Site-to-Site VPN

## Status
**ACCEPTED** [CONFIRMED INVARIANT] (INV-07)

## Context
Tanit-Sense utilizes two distinct physical hardware environments: an **OVHcloud CPU Server** hosting application logic, databases, and time-series ML, and an **NVIDIA DGX Spark** hosting GPU-accelerated local LLM inference (vLLM) and embedding models. Exposing DGX Spark endpoints to the public internet would create severe security vulnerabilities.

## Decision
We connect the OVHcloud CPU server and NVIDIA DGX Spark via an encrypted **WireGuard Site-to-Site VPN** tunnel (`10.100.0.0/24`). Zero inference ports are exposed to the public internet. Communication between LangGraph workers and the vLLM server occurs strictly over private VPN IPs (`10.100.0.1` $\leftrightarrow$ `10.100.0.2`).

## Consequences
### Positive
- Zero public attack surface on the DGX Spark compute node.
- High-throughput, low-overhead kernel-level encryption via WireGuard.
- Clear physical and logistical separation between core business logic and AI compute.
### Negative / Trade-offs
- Requires configuring and maintaining the WireGuard kernel interface on both hosts.
