"""Vercel/FastAPI entrypoint for the CLIMATE service."""

from src.climate_migration.api import app

__all__ = ["app"]
