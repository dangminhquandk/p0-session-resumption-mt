"""Repository hygiene, 17-column runs.csv schema, and Day-1 scaffold tests."""

from __future__ import annotations

import csv
from pathlib import Path
import re
import subprocess
import sys

import pytest

from exp.schema import (
    RUNS_CSV_COLUMNS,
    RunRecord,
    init_runs_csv,
    validate_config,
    validate_runs_csv_header,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def test_runs_csv_header_only_and_17_columns() -> None:
    """data/runs.csv must have the exact 17-column header and valid 17-column rows."""
    runs_path = PROJECT_ROOT / "data" / "runs.csv"
    validate_runs_csv_header(runs_path)
    with runs_path.open("r", newline="", encoding="utf-8") as handle:
        rows = list(csv.reader(handle))
    assert len(rows) >= 1
    assert tuple(rows[0]) == RUNS_CSV_COLUMNS
    assert len(RUNS_CSV_COLUMNS) == 17
    assert all(len(row) == 17 for row in rows)


def test_run_record_serialization_and_invariants(tmp_path: Path) -> None:
    """RunRecord serializes cleanly and rejects invalid killed / n_interrupts values."""
    csv_path = tmp_path / "runs.csv"
    init_runs_csv(csv_path)
    validate_runs_csv_header(csv_path)

    rec = RunRecord(
        exp="E1",
        workflow="A",
        mutant_id="",
        config="full",
        strategy="exhaustive",
        seed=20261207,
        schedule_id="s_0",
        cut_k="1",
        cut_class="start",
        n_interrupts=1,
        killed=0,
        mr_violated="",
        diff_fields="",
        runs_to_kill=0,
        time_ms=1.25,
        norm_level="N3",
        noise_level="Z0",
    )
    row = rec.to_row()
    assert len(row) == 17
    assert row[14] == "1.250"

    with pytest.raises(ValueError, match="killed"):
        RunRecord(**{**rec.__dict__, "killed": 2}).to_row()
    with pytest.raises(ValueError, match="n_interrupts"):
        RunRecord(**{**rec.__dict__, "n_interrupts": -1}).to_row()


def test_default_config_valid() -> None:
    """configs/default.yaml validates cleanly against Section 1 workflow cut rules."""
    cfg = validate_config(PROJECT_ROOT / "configs" / "default.yaml")
    assert cfg["base_seed"] == 20261207
    assert cfg["default_norm_level"] == "N3"


def test_no_wall_clock_or_global_random_in_sut_mr_gen() -> None:
    """Verify SUT, MR, and Generator modules never call wall-clock or global random functions."""
    forbidden_patterns = (
        re.compile(r"datetime\.now\("),
        re.compile(r"\btime\.time\("),
        re.compile(r"\btime\.sleep\("),
        re.compile(r"\brandom\.(?:randint|choice|choices|shuffle|sample|random)\("),
    )
    for folder in ("sut", "mr", "gen"):
        for py_file in sorted((PROJECT_ROOT / folder).glob("*.py")):
            text = py_file.read_text(encoding="utf-8")
            for pat in forbidden_patterns:
                assert pat.search(text) is None, f"Forbidden call {pat.pattern} in {py_file}"


def test_docs_have_no_personal_absolute_paths() -> None:
    """Verify README and docs markdown files use relative paths without personal directories."""
    md_paths = [PROJECT_ROOT / "README.md", *sorted((PROJECT_ROOT / "docs").glob("*.md"))]
    for md_path in md_paths:
        text = md_path.read_text(encoding="utf-8")
        assert "/Users/" not in text, f"Found hardcoded /Users/ path in {md_path}"


def test_day1_experiment_scaffolds_run_cleanly() -> None:
    """Pending experiment scaffold CLIs exp.e2..exp.e4 validate config/CSV and exit 0."""
    for mod in ("exp.e2", "exp.e3", "exp.e4"):
        proc = subprocess.run(
            [sys.executable, "-m", mod, "--config", "configs/default.yaml", "--out", "data/runs.csv"],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        assert proc.returncode == 0, proc.stderr
        assert "Scaffold ready" in proc.stdout
