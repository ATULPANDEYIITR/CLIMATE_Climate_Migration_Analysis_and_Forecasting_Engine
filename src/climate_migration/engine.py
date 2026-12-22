"""High-level dataset summary, regional training, and scenario forecasting."""

from __future__ import annotations

import math
from collections import defaultdict
from collections.abc import Iterable
from pathlib import Path

import numpy as np

from .data import load_records, validate_records
from .errors import ForecastError, ModelTrainingError
from .model import RidgeRegressor
from .schema import ClimateMigrationRecord, ClimateScenario

MIN_TRAINING_OBSERVATIONS = 5


class ClimateMigrationEngine:
    """Analyse observed regional data and forecast supplied future scenarios."""

    def __init__(
        self,
        records: Iterable[ClimateMigrationRecord],
        alpha: float = 1.0,
    ) -> None:
        if not math.isfinite(alpha) or alpha <= 0:
            raise ValueError("Ridge alpha must be a finite positive number.")
        self.records = validate_records(list(records))
        self.alpha = alpha
        self._by_region: dict[str, list[ClimateMigrationRecord]] = defaultdict(list)
        for record in self.records:
            self._by_region[record.region].append(record)
        self._models: dict[str, RidgeRegressor] = {}
        self._training_report: dict | None = None

    @classmethod
    def from_csv(
        cls, path: str | Path, alpha: float = 1.0
    ) -> ClimateMigrationEngine:
        return cls(load_records(path), alpha=alpha)

    def summary(self) -> dict:
        regions = []
        ordered_regions = sorted(
            self._by_region.items(), key=lambda pair: pair[0].casefold()
        )
        for region, observations in ordered_regions:
            years = [item.year for item in observations]
            regions.append(
                {
                    "region": region,
                    "observations": len(observations),
                    "first_year": min(years),
                    "last_year": max(years),
                }
            )
        return {
            "total_observations": len(self.records),
            "region_count": len(regions),
            "regions": regions,
        }

    def train(self) -> dict:
        """Evaluate a temporal holdout, then fit each region on all observations."""
        models: dict[str, RidgeRegressor] = {}
        regional_reports: list[dict] = []
        all_actual: list[float] = []
        all_predicted: list[float] = []
        all_baseline_errors: list[float] = []

        ordered_regions = sorted(
            self._by_region.items(), key=lambda pair: pair[0].casefold()
        )
        for region, observations in ordered_regions:
            if len(observations) < MIN_TRAINING_OBSERVATIONS:
                raise ModelTrainingError(
                    f"Region {region!r} has {len(observations)} observations; "
                    f"at least {MIN_TRAINING_OBSERVATIONS} are required."
                )

            report = {
                "region": region,
                "observations": len(observations),
                "validation_method": "temporal_holdout",
                "holdout_observations": 0,
                "mae_people": None,
                "rmse_people": None,
                "persistence_baseline_mae_people": None,
                "persistence_baseline_rmse_people": None,
                "ridge_mae_improvement_vs_persistence_people": None,
            }
            holdout_size = max(1, math.ceil(len(observations) * 0.2))
            training_rows = observations[:-holdout_size]
            holdout_rows = observations[-holdout_size:]
            if len(training_rows) >= MIN_TRAINING_OBSERVATIONS:
                validation_model = RidgeRegressor(alpha=self.alpha).fit(
                    training_rows
                )
                actual = [item.net_migration for item in holdout_rows]
                predicted = [
                    validation_model.predict(
                        ClimateScenario(
                            year=item.year,
                            region=item.region,
                            temperature_anomaly_c=item.temperature_anomaly_c,
                            precipitation_anomaly_pct=(
                                item.precipitation_anomaly_pct
                            ),
                            drought_index=item.drought_index,
                            population_exposed=item.population_exposed,
                        )
                    )
                    for item in holdout_rows
                ]
                errors = [
                    prediction - observed
                    for prediction, observed in zip(
                        predicted, actual, strict=True
                    )
                ]
                report["holdout_observations"] = len(holdout_rows)
                report["mae_people"] = float(np.mean(np.abs(errors)))
                report["rmse_people"] = float(
                    np.sqrt(np.mean(np.square(errors)))
                )
                baseline_prediction = training_rows[-1].net_migration
                baseline_errors = [baseline_prediction - value for value in actual]
                report["persistence_baseline_mae_people"] = float(
                    np.mean(np.abs(baseline_errors))
                )
                report["persistence_baseline_rmse_people"] = float(
                    np.sqrt(np.mean(np.square(baseline_errors)))
                )
                report["ridge_mae_improvement_vs_persistence_people"] = (
                    report["persistence_baseline_mae_people"] - report["mae_people"]
                )
                all_baseline_errors.extend(baseline_errors)
                all_actual.extend(actual)
                all_predicted.extend(predicted)
            else:
                report["validation_method"] = (
                    "not_available_insufficient_history"
                )

            models[region] = RidgeRegressor(alpha=self.alpha).fit(observations)
            regional_reports.append(report)

        self._models = models
        if all_actual:
            aggregate_errors = [
                prediction - actual
                for prediction, actual in zip(
                    all_predicted, all_actual, strict=True
                )
            ]
            aggregate = {
                "holdout_observations": len(all_actual),
                "mae_people": float(np.mean(np.abs(aggregate_errors))),
                "rmse_people": float(
                    np.sqrt(np.mean(np.square(aggregate_errors)))
                ),
                "persistence_baseline_mae_people": float(
                    np.mean(np.abs(all_baseline_errors))
                ),
                "persistence_baseline_rmse_people": float(
                    np.sqrt(np.mean(np.square(all_baseline_errors)))
                ),
                "ridge_mae_improvement_vs_persistence_people": float(
                    np.mean(np.abs(all_baseline_errors))
                    - np.mean(np.abs(aggregate_errors))
                ),
            }
        else:
            aggregate = {
                "holdout_observations": 0,
                "mae_people": None,
                "rmse_people": None,
                "persistence_baseline_mae_people": None,
                "persistence_baseline_rmse_people": None,
                "ridge_mae_improvement_vs_persistence_people": None,
            }
        self._training_report = {
            "algorithm": "region_specific_ridge_regression",
            "ridge_alpha": self.alpha,
            "target": "annual_net_migration_people",
            "temporal_benchmark": "last_observation_persistence",
            "features": [
                "year_offset",
                "temperature_anomaly_c",
                "precipitation_anomaly_pct",
                "drought_index",
                "log_population_exposed",
            ],
            "aggregate_temporal_holdout": aggregate,
            "regions": regional_reports,
            "interpretation": (
                "Exploratory conditional estimates only. Associations are not "
                "causal effects; forecasts depend on supplied scenarios and "
                "dataset quality."
            ),
        }
        return self._training_report

    def forecast(self, scenarios: Iterable[ClimateScenario]) -> dict:
        scenario_list = list(scenarios)
        if not scenario_list:
            raise ForecastError("At least one future scenario is required.")
        if len(scenario_list) > 1000:
            raise ForecastError(
                "A forecast request may contain at most 1,000 scenarios."
            )

        seen: set[tuple[str, int]] = set()
        for scenario in scenario_list:
            key = (scenario.region, scenario.year)
            if key in seen:
                raise ForecastError(
                    f"Duplicate forecast scenario for region "
                    f"{scenario.region!r}, year {scenario.year}."
                )
            seen.add(key)

        if not self._models:
            self.train()

        results = []
        for scenario in scenario_list:
            model = self._models.get(scenario.region)
            if model is None:
                raise ForecastError(
                    f"No historical model is available for region "
                    f"{scenario.region!r}."
                )
            latest_year = max(
                item.year for item in self._by_region[scenario.region]
            )
            if scenario.year <= latest_year:
                raise ForecastError(
                    f"Scenario year {scenario.year} for region "
                    f"{scenario.region!r} must be later than the latest "
                    f"observed year ({latest_year})."
                )
            try:
                prediction = model.predict(scenario)
            except (ArithmeticError, RuntimeError) as exc:
                raise ForecastError(str(exc)) from exc
            results.append(
                {
                    "region": scenario.region,
                    "year": scenario.year,
                    "predicted_net_migration_people": round(prediction, 2),
                    "sign_interpretation": (
                        "positive means net inflow; negative means net outflow"
                    ),
                }
            )
        return {
            "model": "region_specific_ridge_regression",
            "forecasts": results,
            "warning": (
                "These are conditional exploratory estimates, not causal "
                "predictions. Climate and exposed-population inputs are "
                "user-supplied scenarios."
            ),
        }
