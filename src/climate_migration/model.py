"""Standardized ridge-regression baseline."""

from __future__ import annotations

from dataclasses import dataclass
import math

import numpy as np

from .schema import ClimateMigrationRecord, ClimateScenario


def _features(item: ClimateMigrationRecord | ClimateScenario, base_year: int) -> np.ndarray:
    return np.asarray(
        [
            item.year - base_year,
            item.temperature_anomaly_c,
            item.precipitation_anomaly_pct,
            item.drought_index,
            math.log1p(item.population_exposed),
        ],
        dtype=float,
    )


@dataclass(slots=True)
class RidgeRegressor:
    alpha: float = 1.0
    base_year: int = 0
    mean_: np.ndarray | None = None
    scale_: np.ndarray | None = None
    coefficients_: np.ndarray | None = None

    def fit(self, records: list[ClimateMigrationRecord]) -> "RidgeRegressor":
        if not records:
            raise ValueError("At least one observation is required.")
        self.base_year = min(record.year for record in records)
        x = np.vstack([_features(record, self.base_year) for record in records])
        y = np.asarray([record.net_migration for record in records], dtype=float)
        self.mean_ = x.mean(axis=0)
        self.scale_ = x.std(axis=0)
        self.scale_[self.scale_ < 1e-12] = 1.0
        standardized = (x - self.mean_) / self.scale_
        design = np.column_stack([np.ones(len(records)), standardized])
        penalty = np.eye(design.shape[1], dtype=float) * self.alpha
        penalty[0, 0] = 0.0
        self.coefficients_ = np.linalg.solve(
            design.T @ design + penalty, design.T @ y
        )
        return self

    def predict(self, scenario: ClimateScenario) -> float:
        if self.mean_ is None or self.scale_ is None or self.coefficients_ is None:
            raise RuntimeError("Model has not been fitted.")
        row = (_features(scenario, self.base_year) - self.mean_) / self.scale_
        result = float(np.r_[1.0, row] @ self.coefficients_)
        if not math.isfinite(result):
            raise ArithmeticError("The model produced a non-finite forecast.")
        return result
