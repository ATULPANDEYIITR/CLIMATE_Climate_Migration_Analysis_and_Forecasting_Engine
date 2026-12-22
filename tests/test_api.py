from __future__ import annotations

from fastapi.testclient import TestClient

from climate_migration.api import create_app


def test_health_endpoint_reports_service_and_dataset_state(tmp_path) -> None:
    client = TestClient(create_app(tmp_path / "missing.csv"))
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "dataset_configured": False}


def test_summary_endpoint_returns_503_without_dataset(tmp_path) -> None:
    client = TestClient(create_app(tmp_path / "missing.csv"))
    response = client.get("/api/v1/summary")
    assert response.status_code == 503
    assert "Cannot access dataset" in response.json()["detail"]


def test_summary_and_training_endpoints_use_configured_dataset(write_dataset, sample_rows) -> None:
    client = TestClient(create_app(write_dataset(sample_rows)))
    summary = client.get("/api/v1/summary")
    training = client.post("/api/v1/train")
    assert summary.status_code == 200
    assert summary.json()["total_observations"] == 10
    assert training.status_code == 200
    assert training.json()["algorithm"] == "region_specific_ridge_regression"


def test_forecast_endpoint_validates_future_scenario(write_dataset, sample_rows) -> None:
    client = TestClient(create_app(write_dataset(sample_rows)))
    payload = {
        "scenarios": [
            {
                "year": 2020,
                "region": "Test Region",
                "temperature_anomaly_c": 0.9,
                "precipitation_anomaly_pct": -12,
                "drought_index": -1.4,
                "population_exposed": 21000,
            }
        ]
    }
    response = client.post("/api/v1/forecast", json=payload)
    assert response.status_code == 200
    assert response.json()["forecasts"][0]["year"] == 2020


def test_forecast_endpoint_rejects_extra_fields(write_dataset, sample_rows) -> None:
    client = TestClient(create_app(write_dataset(sample_rows)))
    payload = {
        "scenarios": [
            {
                "year": 2020,
                "region": "Test Region",
                "temperature_anomaly_c": 0.9,
                "precipitation_anomaly_pct": -12,
                "drought_index": -1.4,
                "population_exposed": 21000,
                "untrusted": "ignored?",
            }
        ]
    }
    assert client.post("/api/v1/forecast", json=payload).status_code == 422
