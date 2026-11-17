import math

from pydantic import AliasChoices, BaseModel, Field


class ReplenishmentInput(BaseModel):
    on_hand_units: int = Field(ge=0, description="Physical units on shelf/backroom")
    in_transit_units: int = Field(default=0, ge=0, description="Shipped units in transit")
    committed_units: int = Field(
        default=0, ge=0, description="Reserved or sold but unfulfilled units"
    )
    mean_daily_demand: float = Field(gt=0.0, description="Net daily demand velocity d_realized")
    std_daily_demand: float = Field(
        ge=0.0, description="Standard deviation of daily demand sigma_D"
    )
    mean_lead_time_days: float = Field(gt=0.0, description="Mean delivery lead time L")
    std_lead_time_days: float = Field(default=0.0, ge=0.0, description="Lead time variance sigma_L")
    service_level_z: float = Field(
        default=1.645, description="Z-score (1.645 for 95% service level)"
    )
    carton_pack_qty: int = Field(default=1, ge=1, description="Packaging multiple (PCB)")
    min_order_qty: int = Field(default=1, ge=1, description="Supplier Minimum Order Quantity (MOQ)")
    unit_retail_price: float = Field(gt=0.0, description="Store selling price in TND")
    base_wholesale_price: float = Field(
        gt=0.0,
        validation_alias=AliasChoices("base_wholesale_price", "c1_wholesale_price"),
        description="Base wholesale unit price in TND",
    )
    tiered_prices: dict[int, float] | None = Field(
        default=None, description="Volume tier brackets: {min_units: unit_price}"
    )
    holding_cost_rate_annual: float = Field(
        default=0.20, description="Annual inventory holding cost rate (20%)"
    )

    @property
    def c1_wholesale_price(self) -> float:
        return self.base_wholesale_price


class ReplenishmentDecision(BaseModel):
    effective_inventory: int
    safety_stock: int
    reorder_point: int
    raw_deficit: int
    is_restock_needed: bool
    recommended_quantity: int
    carton_count: int
    unlocked_price_tier: str
    effective_unit_cost: float
    total_landed_procurement_cost: float
    projected_net_margin_tnd: float
    reason_code: str


class ReplenishmentSolver:
    """Pure deterministic replenishment and order sizing solver."""

    PLATFORM_FEE_RATE: float = 0.03  # G. Flux +3% platform clearing fee

    @classmethod
    def calculate_effective_inventory(cls, on_hand: int, in_transit: int, committed: int) -> int:
        return max(0, on_hand + in_transit - committed)

    @classmethod
    def calculate_safety_stock(
        cls, mean_demand: float, std_demand: float, mean_lead: float, std_lead: float, z: float
    ) -> int:
        """Conjoined demand and lead-time variability safety stock:

        SS = Z * sqrt(L * sigma_D^2 + D^2 * sigma_L^2)
        """
        variance_combined = (mean_lead * (std_demand**2)) + ((mean_demand**2) * (std_lead**2))
        return int(math.ceil(z * math.sqrt(variance_combined)))

    @classmethod
    def calculate_reorder_point(
        cls, mean_demand: float, mean_lead: float, safety_stock: int
    ) -> int:
        return int(math.ceil((mean_demand * mean_lead) + safety_stock))

    @classmethod
    def optimize_order_quantity(cls, inp: ReplenishmentInput) -> ReplenishmentDecision:
        eff_inv = cls.calculate_effective_inventory(
            inp.on_hand_units, inp.in_transit_units, inp.committed_units
        )
        ss = cls.calculate_safety_stock(
            inp.mean_daily_demand,
            inp.std_daily_demand,
            inp.mean_lead_time_days,
            inp.std_lead_time_days,
            inp.service_level_z,
        )
        rop = cls.calculate_reorder_point(inp.mean_daily_demand, inp.mean_lead_time_days, ss)

        raw_deficit = max(0, rop - eff_inv)

        if raw_deficit == 0:
            return ReplenishmentDecision(
                effective_inventory=eff_inv,
                safety_stock=ss,
                reorder_point=rop,
                raw_deficit=0,
                is_restock_needed=False,
                recommended_quantity=0,
                carton_count=0,
                unlocked_price_tier="NONE",
                effective_unit_cost=inp.c1_wholesale_price,
                total_landed_procurement_cost=0.0,
                projected_net_margin_tnd=0.0,
                reason_code="STOCK_SUFFICIENT",
            )

        # Round deficit up to carton multiple (PCB) and enforce MOQ
        pack_units = math.ceil(raw_deficit / inp.carton_pack_qty) * inp.carton_pack_qty
        base_order_qty = max(inp.min_order_qty, pack_units)

        # Evaluate volume discount tier jump if tiered pricing exists
        selected_qty = base_order_qty
        selected_price = inp.c1_wholesale_price
        selected_tier = "STANDARD"

        if inp.tiered_prices:
            holding_cost_daily = (inp.holding_cost_rate_annual / 365.0) * inp.c1_wholesale_price
            holding_window_days = 30.0

            sorted_tiers = sorted(inp.tiered_prices.items(), key=lambda x: x[0])
            for tier_min_qty, tier_price in sorted_tiers:
                if tier_min_qty > base_order_qty:
                    if tier_min_qty <= base_order_qty * 1.5:
                        incremental_units = tier_min_qty - base_order_qty
                        unit_savings = inp.c1_wholesale_price - tier_price
                        total_savings = unit_savings * tier_min_qty
                        incremental_holding_cost = (
                            incremental_units * holding_cost_daily * holding_window_days
                        )

                        if total_savings > incremental_holding_cost:
                            aligned_tier_qty = (
                                math.ceil(tier_min_qty / inp.carton_pack_qty) * inp.carton_pack_qty
                            )
                            selected_qty = aligned_tier_qty
                            selected_price = tier_price
                            selected_tier = f"TIER_{tier_min_qty}"

        cartons = selected_qty // inp.carton_pack_qty
        wholesale_subtotal = selected_qty * selected_price
        landed_procurement_cost = wholesale_subtotal * (1.0 + cls.PLATFORM_FEE_RATE)

        retail_revenue = selected_qty * inp.unit_retail_price
        projected_net_margin = retail_revenue - landed_procurement_cost

        return ReplenishmentDecision(
            effective_inventory=eff_inv,
            safety_stock=ss,
            reorder_point=rop,
            raw_deficit=raw_deficit,
            is_restock_needed=True,
            recommended_quantity=selected_qty,
            carton_count=cartons,
            unlocked_price_tier=selected_tier,
            effective_unit_cost=selected_price,
            total_landed_procurement_cost=round(landed_procurement_cost, 2),
            projected_net_margin_tnd=round(projected_net_margin, 2),
            reason_code="RESTOCK_REQUIRED_DEFICIT",
        )
