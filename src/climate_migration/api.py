"""FastAPI application exposing the climate-migration engine."""

from __future__ import annotations

import hmac
import logging
import os
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from .engine import ClimateMigrationEngine
from .errors import ClimateMigrationError
from .schema import ClimateScenario

logger = logging.getLogger(__name__)


class ScenarioPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    year: int = Field(ge=1900, le=2200)
    region: str = Field(min_length=1, max_length=120)
    temperature_anomaly_c: float = Field(ge=-20, le=20, allow_inf_nan=False)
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
    configured_api_key = os.getenv("CLIMATE_API_KEY", "").strip()
    if configured_api_key and len(configured_api_key) < 32:
        raise RuntimeError("CLIMATE_API_KEY must contain at least 32 characters.")
    app = FastAPI(
        title="CLIMATE Climate Migration Analysis and Forecasting Engine",
        version="0.1.0",
        description=(
            "Exploratory regional analysis and conditional forecasts from "
            "user-supplied climate scenarios. Outputs are not causal claims."
        ),
    )

    def require_api_key(
        x_api_key: Annotated[str | None, Header(alias="X-API-Key")] = None,
        authorization: Annotated[str | None, Header()] = None,
    ) -> None:
        """Protect analysis routes when an API key is configured."""
        if not configured_api_key:
            return
        supplied_key = x_api_key
        if supplied_key is None and authorization:
            scheme, separator, credential = authorization.partition(" ")
            if separator and scheme.casefold() == "bearer":
                supplied_key = credential.strip()
        if supplied_key is None or not hmac.compare_digest(
            supplied_key.strip().encode("utf-8"),
            configured_api_key.encode("utf-8"),
        ):
            raise HTTPException(
                status_code=401,
                detail="Valid API key required.",
                headers={"WWW-Authenticate": "Bearer"},
            )

    def get_engine() -> ClimateMigrationEngine:
        try:
            return ClimateMigrationEngine.from_csv(configured_path)
        except ClimateMigrationError as exc:
            logger.error("Climate dataset could not be loaded: %s", type(exc).__name__)
            raise HTTPException(
                status_code=503,
                detail="Dataset is unavailable or invalid.",
            ) from exc

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        """Return strict JSON without echoing rejected input values."""
        details = [
            {
                "loc": [str(part) for part in error.get("loc", ())],
                "msg": error.get("msg", "Invalid request."),
                "type": error.get("type", "value_error"),
            }
            for error in exc.errors()
        ]
        return JSONResponse(status_code=422, content={"detail": details})

    @app.middleware("http")
    async def add_security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        response.headers.setdefault(
            "Permissions-Policy", "camera=(), microphone=(), geolocation=()"
        )
        response.headers.setdefault("Cross-Origin-Resource-Policy", "same-origin")
        response.headers.setdefault("Cache-Control", "no-store")
        return response

    @app.get("/", tags=["operations"])
    def root() -> dict:
        return {
            "service": "CLIMATE Climate Migration Analysis and Forecasting Engine",
            "version": "0.1.0",
            "health": "/health",
            "readiness": "/ready",
            "documentation": "/docs",
        }

    @app.get("/health", tags=["operations"])
    def health() -> dict:
        """Liveness probe. Dataset validity is reported by /ready."""
        return {
            "status": "ok",
            "dataset_configured": configured_path.is_file(),
        }

    @app.get("/ready", tags=["operations"])
    def readiness() -> dict:
        """Readiness probe that verifies the configured CSV can be loaded."""
        engine = get_engine()
        return {
            "status": "ready",
            "total_observations": len(engine.records),
            "region_count": len(engine.summary()["regions"]),
        }

    @app.get("/api/v1/summary", tags=["analysis"], dependencies=[Depends(require_api_key)])
    def summary() -> dict:
        return get_engine().summary()

    @app.post("/api/v1/train", tags=["models"], dependencies=[Depends(require_api_key)])
    def train() -> dict:
        engine = get_engine()
        try:
            return engine.train()
        except ClimateMigrationError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

    @app.post(
        "/api/v1/forecast",
        tags=["forecasting"],
        dependencies=[Depends(require_api_key)],
    )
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
