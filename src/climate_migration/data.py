"""CSV ingestion and dataset integrity checks."""

from __future__ import annotations

import csv
from pathlib import Path

from .errors import DataValidationError
from .schema import REQUIRED_COLUMNS, ClimateMigrationRecord

MAX_FILE_BYTES = 100 * 1024 * 1024
MAX_DATA_ROWS = 1_000_000


def validate_records(records: list[ClimateMigrationRecord]) -> list[ClimateMigrationRecord]:
    if not records:
        raise DataValidationError("The dataset contains no observation rows.")
    if len(records) > MAX_DATA_ROWS:
        raise DataValidationError(f"The dataset exceeds the {MAX_DATA_ROWS:,}-row safety limit.")
    seen: set[tuple[str, int]] = set()
    for index, record in enumerate(records, start=2):
        key = (record.region, record.year)
        if key in seen:
            raise DataValidationError(
                f"Duplicate region-year observation at data row {index}: "
                f"{record.region!r}, {record.year}."
            )
        seen.add(key)
    return sorted(records, key=lambda item: (item.region.casefold(), item.year))


def load_records(path: str | Path) -> list[ClimateMigrationRecord]:
    source = Path(path)
    try:
        size = source.stat().st_size
    except OSError as exc:
        raise DataValidationError(f"Cannot access dataset {source}: {exc}") from exc
    if size > MAX_FILE_BYTES:
        raise DataValidationError("Dataset exceeds the 100 MiB file-size limit.")

    records: list[ClimateMigrationRecord] = []
    try:
        with source.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            if not reader.fieldnames:
                raise DataValidationError("Dataset is missing a CSV header row.")
            if len(reader.fieldnames) != len(set(reader.fieldnames)):
                raise DataValidationError("Dataset contains duplicate column names.")
            missing = sorted(set(REQUIRED_COLUMNS) - set(reader.fieldnames))
            if missing:
                raise DataValidationError(
                    f"Dataset is missing required columns: {', '.join(missing)}."
                )
            for row_number, row in enumerate(reader, start=2):
                if row_number - 1 > MAX_DATA_ROWS:
                    raise DataValidationError("Dataset exceeds the one-million-row safety limit.")
                if row is None or all(
                    value is None or not str(value).strip() for value in row.values()
                ):
                    continue
                try:
                    records.append(ClimateMigrationRecord.from_mapping(row))
                except DataValidationError as exc:
                    raise DataValidationError(f"CSV row {row_number}: {exc}") from exc
    except (OSError, UnicodeError, csv.Error) as exc:
        raise DataValidationError(f"Unable to read CSV dataset {source}: {exc}") from exc
    return validate_records(records)
