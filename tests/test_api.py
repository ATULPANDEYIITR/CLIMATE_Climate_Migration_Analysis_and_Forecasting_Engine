from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from climate_migration.api import create_app


def test_root_endpoint_describes_service(tmp_path) -> None:
    response = TestClient(create_app(tmp_path / "missing.csv")).get("/")
    assert response.status_code == 200
    assert response.json()["service"].startswith("CLIMATE")
    assert response.json()["readiness"] == "/ready"


def test_health_endpoint_reports_service_and_dataset_state(tmp_path) -> None:
    response = TestClient(create_app(tmp_path / "missing.csv")).get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "dataset_configured": False}


def test_readiness_endpoint_returns_503_without_dataset(tmp_path) -> None:
    response = TestClient(create_app(tmp_path / "missing.csv")).get("/ready")
    assert response.status_code == 503
    assert response.json()["detail"] == "Dataset is unavailable or invalid."


def test_summary_endpoint_returns_503_without_dataset(tmp_path) -> None:
    client = TestClient(create_app(tmp_path / "missing.csv"))
    response = client.get("/api/v1/summary")
    assert response.status_code == 503
    assert response.json()["detail"] == "Dataset is unavailable or invalid."


def test_summary_and_training_endpoints_use_configured_dataset(
    write_dataset, sample_rows, monkeypatch
) -> None:
    monkeypatch.delenv("CLIMATE_API_KEY", raising=False)
    client = TestClient(create_app(write_dataset(sample_rows)))
    summary = client.get("/api/v1/summary")
    training = client.post("/api/v1/train")
    assert summary.status_code == 200
    assert summary.json()["total_observations"] == 10
    readiness = client.get("/ready")
    assert readiness.status_code == 200
    assert readiness.json() == {
        "status": "ready",
        "total_observations": 10,
        "region_count": 1,
    }
    assert training.status_code == 200
    assert training.json()["algorithm"] == "region_specific_ridge_regression"


def test_forecast_endpoint_validates_future_scenario(
    write_dataset, sample_rows, monkeypatch
) -> None:
    monkeypatch.delenv("CLIMATE_API_KEY", raising=False)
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


def test_forecast_endpoint_rejects_extra_fields(
    write_dataset, sample_rows, monkeypatch
) -> None:
    monkeypatch.delenv("CLIMATE_API_KEY", raising=False)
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
    response = client.post(
        "/api/v1/forecast",
        content=(
            '{"scenarios":[{"year":2020,"region":"Test Region",'
            '"temperature_anomaly_c":NaN,"precipitation_anomaly_pct":-12,'
            '"drought_index":-1.4,"population_exposed":21000}]}'
        ),
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 422


def test_analysis_endpoints_require_configured_api_key(
    write_dataset, sample_rows, monkeypatch
) -> None:
    monkeypatch.setenv("CLIMATE_API_KEY", "test-secret-key-with-at-least-32-characters")
    client = TestClient(create_app(write_dataset(sample_rows)))
    assert client.get("/api/v1/summary").status_code == 401
    assert client.get(
        "/api/v1/summary", headers={"X-API-Key": "wrong"}
    ).status_code == 401
    response = client.get(
        "/api/v1/summary", headers={"X-API-Key": "test-secret-key-with-at-least-32-characters"}
    )
    assert response.status_code == 200


def test_analysis_accepts_bearer_api_key(
    write_dataset, sample_rows, monkeypatch
) -> None:
    monkeypatch.setenv("CLIMATE_API_KEY", "test-secret-key-with-at-least-32-characters")
    client = TestClient(create_app(write_dataset(sample_rows)))
    response = client.get(
        "/api/v1/summary",
        headers={"Authorization": "Bearer test-secret-key-with-at-least-32-characters"},
    )
    assert response.status_code == 200


def test_liveness_and_readiness_remain_public_when_api_key_is_enabled(
    tmp_path, monkeypatch
) -> None:
    monkeypatch.setenv("CLIMATE_API_KEY", "test-secret-key-with-at-least-32-characters")
    client = TestClient(create_app(tmp_path / "missing.csv"))
    assert client.get("/health").status_code == 200
    assert client.get("/ready").status_code == 503


def test_security_headers_are_returned(tmp_path) -> None:
    response = TestClient(create_app(tmp_path / "missing.csv")).get("/health")
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["cache-control"] == "no-store"


def test_forecast_rejects_non_finite_scenario_values(
    write_dataset, sample_rows, monkeypatch
) -> None:
    monkeypatch.delenv("CLIMATE_API_KEY", raising=False)
    client = TestClient(create_app(write_dataset(sample_rows)))
    payload = {
        "scenarios": [
            {
                "year": 2020,
                "region": "Test Region",
                "temperature_anomaly_c": float("nan"),
                "precipitation_anomaly_pct": -12,
                "drought_index": -1.4,
                "population_exposed": 21000,
            }
        ]
    }
    assert client.post("/api/v1/forecast", json=payload).status_code == 422


def test_api_rejects_short_configured_api_key(monkeypatch) -> None:
    monkeypatch.setenv("CLIMATE_API_KEY", "too-short")
    with pytest.raises(RuntimeError, match="at least 32 characters"):
        create_app("unused.csv")


def test_vercel_entrypoint_exports_fastapi_application(monkeypatch) -> None:
    import importlib
    from pathlib import Path

    monkeypatch.delenv("CLIMATE_API_KEY", raising=False)
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]))
    app_module = importlib.import_module("app")

    assert app_module.app.title.startswith("CLIMATE")
