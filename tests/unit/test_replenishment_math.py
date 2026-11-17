from tanit_sense.domain.replenishment import (
    ReplenishmentInput,
    ReplenishmentSolver,
)


def test_effective_inventory_calculation():
    # On-hand = 20, in-transit = 10, committed = 5 -> effective = 25
    eff = ReplenishmentSolver.calculate_effective_inventory(20, 10, 5)
    assert eff == 25


def test_safety_stock_calculation():
    # Mean demand = 10, std demand = 3, lead time = 4, std lead time = 1, Z = 1.645
    # Variance = 4*(3^2) + (10^2)*(1^2) = 36 + 100 = 136
    # sqrt(136) approx 11.66 * 1.645 approx 19.18 -> ceil = 20
    ss = ReplenishmentSolver.calculate_safety_stock(
        mean_demand=10.0,
        std_demand=3.0,
        mean_lead=4.0,
        std_lead=1.0,
        z=1.645,
    )
    assert ss == 20


def test_no_restock_when_effective_inventory_exceeds_rop():
    inp = ReplenishmentInput(
        on_hand_units=100,
        in_transit_units=20,
        committed_units=0,
        mean_daily_demand=5.0,
        std_daily_demand=1.0,
        mean_lead_time_days=3.0,
        std_lead_time_days=0.0,
        carton_pack_qty=10,
        min_order_qty=20,
        unit_retail_price=50.0,
        c1_wholesale_price=30.0,
    )
    decision = ReplenishmentSolver.optimize_order_quantity(inp)
    assert not decision.is_restock_needed
    assert decision.recommended_quantity == 0
    assert decision.reason_code == "STOCK_SUFFICIENT"


def test_restock_rounds_to_carton_and_satisfies_moq():
    # Demand = 10/day, Lead = 3 days -> Lead demand = 30
    # SS approx 5 -> ROP approx 35
    # On-hand = 10 -> Deficit approx 25
    # Carton = 12, MOQ = 24
    # Rounding 25 to carton gives 36 (3 cartons), which satisfies MOQ of 24
    inp = ReplenishmentInput(
        on_hand_units=10,
        in_transit_units=0,
        committed_units=0,
        mean_daily_demand=10.0,
        std_daily_demand=1.0,
        mean_lead_time_days=3.0,
        std_lead_time_days=0.0,
        carton_pack_qty=12,
        min_order_qty=24,
        unit_retail_price=40.0,
        c1_wholesale_price=25.0,
    )
    decision = ReplenishmentSolver.optimize_order_quantity(inp)
    assert decision.is_restock_needed
    assert decision.recommended_quantity % 12 == 0
    assert decision.recommended_quantity >= 24
    assert decision.carton_count == decision.recommended_quantity // 12
    # Verify landed cost includes +3% G. Flux fee
    expected_subtotal = decision.recommended_quantity * 25.0
    expected_landed = round(expected_subtotal * 1.03, 2)
    assert decision.total_landed_procurement_cost == expected_landed


def test_volume_tier_jump_optimization():
    # Deficit requires 40 units. Carton = 10. MOQ = 20.
    # Base order would be 40 units @ base price = 50 DT (cost = 2000 DT)
    # Tier 50 units @ discounted price = 45 DT (cost = 2250 DT)
    # Savings per unit = 5 DT. Total savings on 50 units = 250 DT.
    # Holding cost on 10 extra units for 30 days is much smaller than 250 DT.
    # Solver should recommend jumping to 50 units to unlock discount tier.
    inp = ReplenishmentInput(
        on_hand_units=5,
        in_transit_units=0,
        committed_units=0,
        mean_daily_demand=10.0,
        std_daily_demand=0.5,
        mean_lead_time_days=4.0,
        std_lead_time_days=0.0,
        carton_pack_qty=10,
        min_order_qty=20,
        unit_retail_price=70.0,
        c1_wholesale_price=50.0,
        tiered_prices={50: 45.0, 100: 40.0},
    )
    decision = ReplenishmentSolver.optimize_order_quantity(inp)
    assert decision.is_restock_needed
    assert decision.recommended_quantity == 50
    assert decision.unlocked_price_tier == "TIER_50"
    assert decision.effective_unit_cost == 45.0
