from __future__ import annotations

import csv
from pathlib import Path

import pytest


@pytest.fixture
def sample_rows() -> list[dict[str, object]]:
    rows = []
    for year in range(2010, 2020):
        index = year - 2010
        rows.append(
            {
                "year": year,
                "region": "Test Region",
                "temperature_anomaly_c": 0.1 + index * 0.07,
                "precipitation_anomaly_pct": 3.0 - index * 1.4,
                "drought_index": -0.1 - index * 0.12,
                "population_exposed": 12000 + index * 850,
                "net_migration": 140 + index * 13,
            }
        )
    return rows


@pytest.fixture
def write_dataset(tmp_path: Path):
    def _write(rows: list[dict[str, object]], name: str = "observations.csv") -> Path:
        path = tmp_path / name
        fieldnames = [
            "year",
            "region",
            "temperature_anomaly_c",
            "precipitation_anomaly_pct",
            "drought_index",
            "population_exposed",
            "net_migration",
        ]
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)

        return path

    return _write
