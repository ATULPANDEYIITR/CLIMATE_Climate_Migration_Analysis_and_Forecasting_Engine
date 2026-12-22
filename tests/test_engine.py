from __future__ import annotations

import math

import pytest

from climate_migration.engine import ClimateMigrationEngine
from climate_migration.errors import ForecastError, ModelTrainingError
from climate_migration.schema import ClimateMigrationRecord, ClimateScenario


def test_summary_reports_regions_and_observation_windows(sample_rows) -> None:
    records = [ClimateMigrationRecord.from_mapping(row) for row in sample_rows]
    engine = ClimateMigrationEngine(records)
    summary = engine.summary()
    assert summary["total_observations"] == 10
    assert summary["region_count"] == 1
    assert summary["regions"][0]["first_year"] == 2010
    assert summary["regions"][0]["last_year"] == 2019


def test_training_uses_temporal_holdout_and_returns_metrics(sample_rows) -> None:
    records = [ClimateMigrationRecord.from_mapping(row) for row in sample_rows]
    engine = ClimateMigrationEngine(records)
    report = engine.train()
    assert report["algorithm"] == "region_specific_ridge_regression"
    assert report["aggregate_temporal_holdout"]["holdout_observations"] == 2
    assert report["aggregate_temporal_holdout"]["mae_people"] >= 0
    assert report["regions"][0]["validation_method"] == "temporal_holdout"
    assert report["temporal_benchmark"] == "last_observation_persistence"
    assert report["aggregate_temporal_holdout"]["persistence_baseline_mae_people"] >= 0
    assert isinstance(
        report["aggregate_temporal_holdout"]["ridge_mae_improvement_vs_persistence_people"],
        float,
    )
    assert report["regions"][0]["persistence_baseline_rmse_people"] >= 0


def test_forecast_is_finite_and_labels_sign_convention(sample_rows) -> None:
    records = [ClimateMigrationRecord.from_mapping(row) for row in sample_rows]
    engine = ClimateMigrationEngine(records)
    scenario = ClimateScenario.from_mapping(
        {
            "year": 2020,
            "region": "Test Region",
            "temperature_anomaly_c": 0.9,
            "precipitation_anomaly_pct": -12,
            "drought_index": -1.4,
            "population_exposed": 21000,
        }
    )
    result = engine.forecast([scenario])
    estimate = result["forecasts"][0]["predicted_net_migration_people"]
    assert math.isfinite(estimate)
    assert result["forecasts"][0]["sign_interpretation"].startswith("positive means")
    assert "not causal" in result["warning"]


def test_training_rejects_region_with_too_few_observations(sample_rows) -> None:
    records = [ClimateMigrationRecord.from_mapping(row) for row in sample_rows[:4]]
    engine = ClimateMigrationEngine(records)
    with pytest.raises(ModelTrainingError, match="at least 5 are required"):
        engine.train()


def test_forecast_rejects_unknown_region(sample_rows) -> None:
    records = [ClimateMigrationRecord.from_mapping(row) for row in sample_rows]
    engine = ClimateMigrationEngine(records)
    scenario = ClimateScenario.from_mapping(
        {
            "year": 2020,
            "region": "Unknown Region",
            "temperature_anomaly_c": 0.9,
            "precipitation_anomaly_pct": -12,
            "drought_index": -1.4,
            "population_exposed": 21000,
        }
    )
    with pytest.raises(ForecastError, match="No historical model"):
        engine.forecast([scenario])


def test_forecast_rejects_non_future_year(sample_rows) -> None:
    records = [ClimateMigrationRecord.from_mapping(row) for row in sample_rows]
    engine = ClimateMigrationEngine(records)
    scenario = ClimateScenario.from_mapping(
        {
            "year": 2019,
            "region": "Test Region",
            "temperature_anomaly_c": 0.9,
            "precipitation_anomaly_pct": -12,
            "drought_index": -1.4,
            "population_exposed": 21000,
        }
    )
    with pytest.raises(ForecastError, match="must be later"):
        engine.forecast([scenario])


def test_forecast_rejects_duplicate_region_year_scenarios(sample_rows) -> None:
    records = [ClimateMigrationRecord.from_mapping(row) for row in sample_rows]
    engine = ClimateMigrationEngine(records)
    scenario = ClimateScenario.from_mapping(
        {
            "year": 2020,
            "region": "Test Region",
            "temperature_anomaly_c": 0.9,
            "precipitation_anomaly_pct": -12,
            "drought_index": -1.4,
            "population_exposed": 21000,
        }
    )
    with pytest.raises(ForecastError, match="Duplicate forecast scenario"):
        engine.forecast([scenario, scenario])


def test_training_reports_benchmark_unavailable_with_short_history(sample_rows) -> None:
    records = [ClimateMigrationRecord.from_mapping(row) for row in sample_rows[:5]]
    report = ClimateMigrationEngine(records).train()
    region = report["regions"][0]
    assert region["validation_method"] == "not_available_insufficient_history"
    assert region["mae_people"] is None
    assert region["persistence_baseline_mae_people"] is None
    assert report["aggregate_temporal_holdout"]["mae_people"] is None
