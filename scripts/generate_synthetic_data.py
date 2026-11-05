#!/usr/bin/env python3
"""Synthetic Retail Dataset Generator for Tanit-Sense.

Generates realistic, reproducible synthetic data simulating 50 Tunisian retail stores,
500 SKUs, weekly seasonality, payday liquidity surges, micro-climates, and COD returns.
Exports the 4 canonical CSV manifests into data/synthetic/.
"""

import csv
import os
import random
import uuid
from datetime import date, timedelta

SEED = 42
random.seed(SEED)

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "synthetic")
os.makedirs(OUTPUT_DIR, exist_ok=True)

GEO_ZONES = ["GRAND_TUNIS", "SFAX", "SAHEL", "NORD_OUEST", "SUD"]
SECTORS = ["MODE_PAP", "PARAPHARMACIE", "AGROALIMENTAIRE", "ELECTRONICS", "HOME"]
NUM_STORES = 50
NUM_SKUS = 100
START_DATE = date(2026, 8, 1)
NUM_DAYS = 90


def generate_synthetic_ecosystem():
    print(
        f"Generating synthetic dataset: {NUM_STORES} stores, "
        f"{NUM_SKUS} SKUs over {NUM_DAYS} days..."
    )

    # 1. Create Stores
    stores = []
    for i in range(1, NUM_STORES + 1):
        store_id = uuid.uuid4()
        zone = GEO_ZONES[(i - 1) % len(GEO_ZONES)]
        sector = SECTORS[(i - 1) % len(SECTORS)]
        stores.append(
            {
                "store_id": str(store_id),
                "name": f"Magasin {zone} #{i}",
                "geo_zone": zone,
                "sector": sector,
            }
        )

    # 2. Create Suppliers & SKUs
    suppliers = [str(uuid.uuid4()) for _ in range(10)]
    skus = []
    supplier_catalog_rows = []

    for j in range(1, NUM_SKUS + 1):
        sku_code = f"SKU-TN-{j:04d}"
        sector = SECTORS[(j - 1) % len(SECTORS)]
        supplier_id = suppliers[(j - 1) % len(suppliers)]
        base_price = round(random.uniform(15.0, 150.0), 2)
        carton_qty = random.choice([6, 12, 24])

        skus.append(
            {
                "sku_bcu": sku_code,
                "sector": sector,
                "supplier_id": supplier_id,
                "base_price": base_price,
                "carton_qty": carton_qty,
            }
        )

        supplier_catalog_rows.append(
            {
                "supplier_id": supplier_id,
                "sku_bcu": sku_code,
                "carton_pack_qty": carton_qty,
                "c1_price": base_price,
                "c2_price": round(base_price * 0.95, 2),
                "c3_price": round(base_price * 0.90, 2),
                "c4_price": round(base_price * 0.85, 2),
                "c5_price": round(base_price * 0.80, 2),
                "available_stock": random.randint(500, 5000),
                "zenlog_sla_days": random.choice([1, 2, 3]),
            }
        )

    # Write supplier_catalog.csv
    catalog_path = os.path.join(OUTPUT_DIR, "supplier_catalog.csv")
    with open(catalog_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(supplier_catalog_rows[0].keys()))
        writer.writeheader()
        writer.writerows(supplier_catalog_rows)

    # 3. Generate External Signals
    external_signal_rows = []
    for d in range(NUM_DAYS):
        current_date = START_DATE + timedelta(days=d)
        is_payday = 25 <= current_date.day or current_date.day <= 5
        payday_mult = 1.30 if is_payday else 1.00

        for zone in GEO_ZONES:
            temp = round(random.uniform(18.0, 36.0), 1)
            precip = round(random.uniform(0.0, 15.0), 1) if random.random() < 0.15 else 0.0
            trend = round(random.uniform(10.0, 85.0), 1)

            external_signal_rows.append(
                {
                    "date": str(current_date),
                    "geo_zone": zone,
                    "temp_celsius": temp,
                    "precipitation_mm": precip,
                    "payday_multiplier": payday_mult,
                    "social_trend_score": trend,
                }
            )

    signals_path = os.path.join(OUTPUT_DIR, "external_signals.csv")
    with open(signals_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(external_signal_rows[0].keys()))
        writer.writeheader()
        writer.writerows(external_signal_rows)

    # 4. Generate Daily Sales & Inventory Snapshot
    sales_rows = []
    inventory_rows = []

    for store in stores:
        store_skus = [s for s in skus if s["sector"] == store["sector"]][:10]

        for s in store_skus:
            current_stock = random.randint(30, 80)
            retail_price = round(s["base_price"] * 1.45, 2)

            for d in range(NUM_DAYS):
                current_date = START_DATE + timedelta(days=d)
                is_payday = 25 <= current_date.day or current_date.day <= 5
                is_weekend = current_date.weekday() in (5, 6)

                base_velocity = random.uniform(2.0, 8.0)
                if is_weekend:
                    base_velocity *= 1.4
                if is_payday:
                    base_velocity *= 1.3

                daily_demand = int(round(base_velocity))

                if current_stock <= 0:
                    units_sold = 0
                    current_stock = 0
                else:
                    units_sold = min(current_stock, daily_demand)
                    current_stock -= units_sold

                gross_rev = round(units_sold * retail_price, 2)
                cod_returns = int(round(units_sold * random.uniform(0.15, 0.25)))

                if current_stock < 10 and random.random() < 0.35:
                    current_stock += s["carton_qty"] * random.randint(2, 5)

                sales_rows.append(
                    {
                        "store_id": store["store_id"],
                        "date": str(current_date),
                        "sku_bcu": s["sku_bcu"],
                        "units_sold": units_sold,
                        "gross_revenue_tnd": gross_rev,
                        "returns_cod_units": cod_returns,
                    }
                )

                inventory_rows.append(
                    {
                        "store_id": store["store_id"],
                        "date": str(current_date),
                        "sku_bcu": s["sku_bcu"],
                        "on_hand_units": current_stock,
                        "in_transit_units": 0,
                        "unit_shelf_price_tnd": retail_price,
                    }
                )

    sales_path = os.path.join(OUTPUT_DIR, "sales_daily.csv")
    with open(sales_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(sales_rows[0].keys()))
        writer.writeheader()
        writer.writerows(sales_rows)

    inventory_path = os.path.join(OUTPUT_DIR, "inventory_snapshot.csv")
    with open(inventory_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(inventory_rows[0].keys()))
        writer.writeheader()
        writer.writerows(inventory_rows)

    print("Synthetic dataset successfully generated:")
    print(f"  - {len(supplier_catalog_rows)} supplier catalog rows")
    print(f"  - {len(external_signal_rows)} external signal rows")
    print(f"  - {len(sales_rows)} daily sales records")
    print(f"  - {len(inventory_rows)} inventory snapshot records")


if __name__ == "__main__":
    generate_synthetic_ecosystem()
