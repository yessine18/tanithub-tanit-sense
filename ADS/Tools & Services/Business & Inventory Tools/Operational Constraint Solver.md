---
tags: [ads/tool, ads/domain/constraints, ads/agent/hybrid-forecast-xai, ads/agent/cart-approval]
cssclasses: [ads-note, ads-green]
status: CONFIRMED
---

# Operational Constraint Solver

## Purpose
Apply inventory, budget, MOQ, pack multiple, supplier availability, delivery window, price, and landed-cost constraints deterministically.

## Output
Feasible proposed quantity, binding constraints, warnings, coverage impact, and recalculation trace.

## Rule
Every manager edit and final submission re-runs this solver against fresh terms.

## Used by
[[Hybrid Forecast & XAI Agent]], [[AI Cart & Approval Agent]]

## Starts when
A forecast becomes a quantity proposal or a manager changes a cart line.

**Example:** A proposed 17 units must be adjusted to an allowed pack multiple of 6.

## Receives
- Forecast need, approved inventory context, budget, MOQ, pack, supplier availability, price, delivery window, and landed cost.

## Main action
- Applies constraints deterministically.
- Recalculates after every edit and immediately before submission.

## Returns
Feasible/rounded quantity, binding constraints, warnings, cost, and coverage impact.

## Next node
[[AI Cart Preparation]] or final approval revalidation.

## Does not
- It does not approve or submit the cart.
- It does not ignore a constraint to match an AI suggestion.
