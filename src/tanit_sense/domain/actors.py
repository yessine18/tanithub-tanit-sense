from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, Field


class SubscriptionTier(StrEnum):
    STARTER = "STARTER"
    PREMIUM = "PREMIUM"
    PREMIUM_TANITHUB = "PREMIUM_TANITHUB"


class LogisticsMode(StrEnum):
    DELEGATED = "DELEGATED"
    HYBRID = "HYBRID"
    INTEGRATED_WAAS = "INTEGRATED_WAAS"


class StoreTenant(BaseModel):
    store_id: UUID
    name: str
    geo_zone: str = Field(description="Grand Tunis, Sfax, Sahel, Nord-Ouest, Sud")
    governorate: str
    subscription_tier: SubscriptionTier = SubscriptionTier.PREMIUM
    logistics_mode: LogisticsMode = LogisticsMode.HYBRID
    monthly_budget_cap_tnd: float | None = None
    is_active: bool = True
