"""Loader and validation models for the controlled Step 3 simulation dataset."""

from __future__ import annotations

import json
from datetime import date
from importlib.resources import files

from pydantic import Field, model_validator

from tanit_sense.agents.tools import ForecastState, StoreCandidateContext
from tanit_sense.domain.contracts import VersionedContract
from tanit_sense.ingestion.contracts import StoreProfileRecord


class SimulationExpectedOutcome(VersionedContract):
    """Observable result expected from the deterministic orchestration path."""

    forecast_state: ForecastState
    card_status: str = Field(min_length=1, max_length=80)
    cart_allowed: bool
    uses_bi_baseline: bool
    final_p50_units: float = Field(ge=0.0)
    final_p90_units: float = Field(ge=0.0)
    replenishment_must_be_zero: bool = False
    limitation_contains: str | None = Field(default=None, max_length=240)

    @model_validator(mode="after")
    def validate_expected_interval(self) -> SimulationExpectedOutcome:
        if self.final_p90_units < self.final_p50_units:
            raise ValueError("expected final_p90_units cannot be below final_p50_units")
        if self.cart_allowed != (self.card_status == "PENDING_APPROVAL"):
            raise ValueError("cart_allowed must match the PENDING_APPROVAL card status")
        return self


class SimulationScenario(VersionedContract):
    """One tenant-scoped input case and its expected observable outcome."""

    scenario_id: str = Field(pattern="^[a-z0-9-]+$", min_length=3, max_length=80)
    title: str = Field(min_length=1, max_length=120)
    description: str = Field(min_length=1, max_length=500)
    tags: set[str] = Field(min_length=1, max_length=12)
    profile: StoreProfileRecord
    candidate: StoreCandidateContext
    expected: SimulationExpectedOutcome

    @model_validator(mode="after")
    def validate_scope_and_expectations(self) -> SimulationScenario:
        if (self.profile.tenant_id, self.profile.store_id) != (
            self.candidate.tenant_id,
            self.candidate.store_id,
        ):
            raise ValueError("profile and candidate must have the same tenant/store scope")
        has_bi = self.candidate.bi_forecast is not None
        if self.expected.uses_bi_baseline != has_bi:
            raise ValueError("uses_bi_baseline must reflect whether a BI result is supplied")
        return self


class SimulationDataset(VersionedContract):
    """Versioned collection with fixed time and explicit scenario coverage."""

    dataset_id: str = Field(min_length=1, max_length=120)
    anchor_date: date
    purpose: str = Field(min_length=1, max_length=500)
    synthetic_only: bool
    accuracy_claims_permitted: bool
    scenarios: list[SimulationScenario] = Field(min_length=6, max_length=50)

    @model_validator(mode="after")
    def validate_dataset_governance(self) -> SimulationDataset:
        if not self.synthetic_only or self.accuracy_claims_permitted:
            raise ValueError(
                "controlled fixtures must be synthetic and cannot support accuracy claims"
            )
        scenario_ids = [scenario.scenario_id for scenario in self.scenarios]
        if len(scenario_ids) != len(set(scenario_ids)):
            raise ValueError("scenario_id values must be unique")
        current_dates = {scenario.candidate.current_date for scenario in self.scenarios}
        if current_dates != {self.anchor_date}:
            raise ValueError("every scenario current_date must match the dataset anchor_date")
        required_tags = {
            "normal",
            "cold-start",
            "missing-bi",
            "stale",
            "conflicting-evidence",
            "insufficient-evidence",
        }
        observed_tags = {tag for scenario in self.scenarios for tag in scenario.tags}
        missing = required_tags - observed_tags
        if missing:
            raise ValueError(
                f"simulation dataset is missing required coverage tags: {sorted(missing)}"
            )
        return self


def load_simulation_dataset() -> SimulationDataset:
    """Load the package-owned v1 fixture without reading or changing the protected data folder."""

    fixture = files("tanit_sense.simulation").joinpath("fixtures", "v1", "scenarios.json")
    payload = json.loads(fixture.read_text(encoding="utf-8"))
    return SimulationDataset.model_validate(payload)


__all__ = [
    "SimulationDataset",
    "SimulationExpectedOutcome",
    "SimulationScenario",
    "load_simulation_dataset",
]
