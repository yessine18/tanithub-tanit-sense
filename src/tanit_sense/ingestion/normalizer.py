"""Deterministic Base Commercial Unit (BCU), COD return netting, and ID mapping helpers."""

from __future__ import annotations

from uuid import NAMESPACE_DNS, UUID, uuid5

TANIT_UUID_NAMESPACE: UUID = uuid5(NAMESPACE_DNS, "tanithub.com")

_REGION_GEO_MAP: dict[str, tuple[str, str]] = {
    "TUNIS 1": ("GRAND_TUNIS", "Tunis"),
    "TUNIS 2": ("GRAND_TUNIS", "Ariana"),
    "SFAX": ("SFAX", "Sfax"),
    "SUD": ("SUD", "Sud"),
    "SAHEL": ("SAHEL", "Sousse"),
    "NORD-OUEST": ("NORD_OUEST", "Beja"),
}


def deterministic_shop_uuid(shop_id: str) -> UUID:
    """Map numeric Strapi shop_id deterministically to a canonical UUIDv5 tenant ID."""
    return uuid5(TANIT_UUID_NAMESPACE, f"shop:{shop_id.strip()}")


def deterministic_supplier_uuid(shop_id: str) -> UUID:
    """Map numeric owner shop_id deterministically to a canonical UUIDv5 supplier ID."""
    return uuid5(TANIT_UUID_NAMESPACE, f"supplier:{shop_id.strip()}")


def map_region_to_geo(region: str, country: str) -> tuple[str, str]:
    """Normalize Strapi region labels to canonical (geo_zone, governorate) pairs."""
    key = region.strip().upper()
    if key in _REGION_GEO_MAP:
        return _REGION_GEO_MAP[key]
    fallback = region.strip().title() or country.strip().title() or "Unknown"
    return (key or "UNKNOWN", fallback)


def convert_to_bcu(quantity: int, pack_multiplier: int = 1) -> int:
    """Convert pack/colis quantities into Base Commercial Units (BCU)."""
    if quantity < 0 or pack_multiplier < 1:
        raise ValueError("quantity must be >= 0 and pack_multiplier must be >= 1")
    return quantity * pack_multiplier


def net_realized_units(units_sold: int, returns_cod_units: int) -> int:
    """Compute realized consumer demand excluding Cash-on-Delivery (COD) returns."""
    if units_sold < 0 or returns_cod_units < 0:
        raise ValueError("units_sold and returns_cod_units must be non-negative")
    return max(0, units_sold - returns_cod_units)
