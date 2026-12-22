from __future__ import annotations

import json

from climate_migration.cli import main


def test_cli_validate_prints_machine_readable_success(write_dataset, sample_rows, capsys) -> None:
    dataset = write_dataset(sample_rows)
    exit_code = main(["validate", str(dataset)])
    output = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert output == {"valid": True, "total_observations": 10}


def test_cli_returns_nonzero_for_missing_dataset(tmp_path, capsys) -> None:
    exit_code = main(["validate", str(tmp_path / "missing.csv")])
    assert exit_code == 2
    assert "error:" in capsys.readouterr().err
