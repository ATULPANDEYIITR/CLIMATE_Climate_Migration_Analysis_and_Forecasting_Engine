"""FastAPI application exposing the climate-migration engine."""

from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from .engine import ClimateMigrationEngine
from .errors import ClimateMigrationError
from .schema import ClimateScenario


class ScenarioPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    year: int = Field(ge=1900, le=2200)
    region: str = Field(min_length=1, max_length=120)
    temperature_anomaly_c: float = Field(
        ge=-20, le=20, allow_inf_nan=False
    )
    precipitation_anomaly_pct: float = Field(
        ge=-100, le=1000, allow_inf_nan=False
    )
    drought_index: float = Field(ge=-10, le=10, allow_inf_nan=False)
    population_exposed: float = Field(
        ge=0, le=1_000_000_000_000, allow_inf_nan=False
    )


class ForecastRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scenarios: list[ScenarioPayload] = Field(min_length=1, max_length=1000)


def create_app(data_path: str | Path | None = None) -> FastAPI:
    configured_value = data_path or os.getenv(
        "CLIMATE_DATA_PATH", "data/climate_migration.csv"
    )
    configured_path = Path(configured_value)
    app = FastAPI(
        title="CLIMATE Climate Migration Analysis and Forecasting Engine",
        version="0.1.0",
        description=(
            "Exploratory regional analysis and conditional forecasts from "
            "user-supplied climate scenarios. Outputs are not causal claims."
        ),
    )

    def get_engine() -> ClimateMigrationEngine:
        try:
            return ClimateMigrationEngine.from_csv(configured_path)
        except ClimateMigrationError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc

    @app.get("/health", tags=["operations"])
    def health() -> dict:
        return {
            "status": "ok",
            "dataset_configured": configured_path.is_file(),
        }

    @app.get("/api/v1/summary", tags=["analysis"])
    def summary() -> dict:
        return get_engine().summary()

    @app.post("/api/v1/train", tags=["models"])
    def train() -> dict:
        engine = get_engine()
        try:
            return engine.train()
        except ClimateMigrationError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

    @app.post("/api/v1/forecast", tags=["forecasting"])
    def forecast(request: ForecastRequest) -> dict:
        engine = get_engine()
        try:
            scenarios = [
                ClimateScenario.from_mapping(item.model_dump())
                for item in request.scenarios
            ]
            return engine.forecast(scenarios)
        except ClimateMigrationError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

    return app


app = create_app()
