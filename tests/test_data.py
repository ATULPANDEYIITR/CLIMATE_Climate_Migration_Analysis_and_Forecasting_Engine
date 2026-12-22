from __future__ import annotations

import csv

import pytest

from climate_migration.data import load_records
from climate_migration.errors import DataValidationError


def test_load_records_parses_and_sorts_by_year(write_dataset, sample_rows) -> None:
    path = write_dataset(list(reversed(sample_rows)))
    records = load_records(path)
    assert len(records) == 10
    assert [record.year for record in records] == list(range(2010, 2020))
    assert records[0].net_migration == 140.0


def test_load_records_rejects_missing_columns(tmp_path) -> None:
    path = tmp_path / "missing.csv"
    path.write_text("year,region\n2010,North\n", encoding="utf-8")
    with pytest.raises(DataValidationError, match="missing required columns"):
        load_records(path)


def test_load_records_rejects_duplicate_region_year(write_dataset, sample_rows) -> None:
    rows = sample_rows + [dict(sample_rows[0])]
    with pytest.raises(DataValidationError, match="Duplicate region-year"):
        load_records(write_dataset(rows))


def test_load_records_rejects_non_finite_values(write_dataset, sample_rows) -> None:
    rows = [dict(row) for row in sample_rows]
    rows[0]["drought_index"] = "NaN"
    with pytest.raises(DataValidationError, match="finite"):
        load_records(write_dataset(rows))


def test_load_records_rejects_empty_dataset(tmp_path) -> None:
    path = tmp_path / "empty.csv"
    path.write_text(
        "year,region,temperature_anomaly_c,precipitation_anomaly_pct,drought_index,"
        "population_exposed,net_migration\n",
        encoding="utf-8",
    )
    with pytest.raises(DataValidationError, match="no observation rows"):
        load_records(path)


def test_load_records_accepts_utf8_bom(tmp_path, sample_rows) -> None:
    path = tmp_path / "bom.csv"
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(sample_rows[0]))
        writer.writeheader()
        writer.writerows(sample_rows)
    assert len(load_records(path)) == 10


def test_load_records_rejects_missing_region_value(write_dataset, sample_rows) -> None:
    rows = [dict(row) for row in sample_rows]
    rows[0]["region"] = None
    with pytest.raises(DataValidationError, match="region must not be empty"):
        load_records(write_dataset(rows))


def test_load_records_rejects_out_of_range_climate_values(write_dataset, sample_rows) -> None:
    rows = [dict(row) for row in sample_rows]
    rows[0]["temperature_anomaly_c"] = 21
    with pytest.raises(DataValidationError, match="temperature_anomaly_c"):
        load_records(write_dataset(rows))
