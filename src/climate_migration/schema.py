"""Validated observation records and future scenarios."""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from .errors import DataValidationError

REQUIRED_COLUMNS = (
    "year",
    "region",
    "temperature_anomaly_c",
    "precipitation_anomaly_pct",
    "drought_index",
    "population_exposed",
    "net_migration",
)


def _year(value: Any) -> int:
    try:
        result = int(str(value).strip())
    except (TypeError, ValueError) as exc:
        raise DataValidationError(f"year must be an integer; got {value!r}.") from exc
    if not 1900 <= result <= 2200:
        raise DataValidationError("year must be between 1900 and 2200.")
    return result


def _number(value: Any, field: str) -> float:
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise DataValidationError(f"{field} must be numeric; got {value!r}.") from exc
    if not math.isfinite(result):
        raise DataValidationError(f"{field} must be finite.")
    return result


def _region(value: Any) -> str:
    if value is None:
        raise DataValidationError("region must not be empty.")
    result = str(value).strip()
    if not result:
        raise DataValidationError("region must not be empty.")
    if len(result) > 120:
        raise DataValidationError("region must not exceed 120 characters.")
    return result


def _climate(values: Mapping[str, Any]) -> tuple[float, float, float, float]:
    temperature = _number(values.get("temperature_anomaly_c"), "temperature_anomaly_c")
    precipitation = _number(values.get("precipitation_anomaly_pct"), "precipitation_anomaly_pct")
    drought = _number(values.get("drought_index"), "drought_index")
    exposed = _number(values.get("population_exposed"), "population_exposed")
    if not -20 <= temperature <= 20:
        raise DataValidationError("temperature_anomaly_c must be between -20 and 20.")
    if not -100 <= precipitation <= 1000:
        raise DataValidationError("precipitation_anomaly_pct must be between -100 and 1000.")
    if not -10 <= drought <= 10:
        raise DataValidationError("drought_index must be between -10 and 10.")
    if not 0 <= exposed <= 1_000_000_000_000:
        raise DataValidationError("population_exposed must be between 0 and 1 trillion.")
    return temperature, precipitation, drought, exposed


@dataclass(frozen=True, slots=True)
class ClimateMigrationRecord:
    year: int
    region: str
    temperature_anomaly_c: float
    precipitation_anomaly_pct: float
    drought_index: float
    population_exposed: float
    net_migration: float

    @classmethod
    def from_mapping(cls, values: Mapping[str, Any]) -> ClimateMigrationRecord:
        year = _year(values.get("year"))
        region = _region(values.get("region"))
        temperature, precipitation, drought, exposed = _climate(values)
        migration = _number(values.get("net_migration"), "net_migration")
        if abs(migration) > 1_000_000_000_000:
            raise DataValidationError("net_migration magnitude must not exceed 1 trillion people.")
        return cls(year, region, temperature, precipitation, drought, exposed, migration)


@dataclass(frozen=True, slots=True)
class ClimateScenario:
    year: int
    region: str
    temperature_anomaly_c: float
    precipitation_anomaly_pct: float
    drought_index: float
    population_exposed: float

    @classmethod
    def from_mapping(cls, values: Mapping[str, Any]) -> ClimateScenario:
        year = _year(values.get("year"))
        region = _region(values.get("region"))
        temperature, precipitation, drought, exposed = _climate(values)
        return cls(year, region, temperature, precipitation, drought, exposed)
