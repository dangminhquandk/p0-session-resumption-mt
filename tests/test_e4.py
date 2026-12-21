"""Comprehensive automated test suite for Experiment E4 (RQ4) and global hygiene."""

from __future__ import annotations

import csv
from pathlib import Path
import re

import pytest

from exp.e4 import run_e4
from exp.schema import RUNS_CSV_COLUMNS, RunRecord, init_runs_csv
from gen.inputs import generate_inputs
from mr.noise import make_noisy_factories
from mr.relations import check_mr1, check_mr2, check_mr3, check_mr4, check_mr5

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def test_noise_injector_determinism_and_z2_mechanisms() -> None:
    """Verify Z0-Z2 noise factories are 100% deterministic and Z2 injects all 4 noise mechanisms cleanly under N3."""
    inp_a = generate_inputs("A", 1, seed=20261207 + 4100)[0]
    inp_b = generate_inputs("B", 1, seed=20261207 + 4200)[0]

    for wf, inp in (("A", inp_a), ("B", inp_b)):
        bf1, sf1 = make_noisy_factories("Z2", seed=12345)
        bf2, sf2 = make_noisy_factories("Z2", seed=12345)

        r1 = check_mr1(wf, inp, cut_k=1, norm_level="N0", clock_seed=77, backend_factory=bf1, session_factory=sf1)
        r2 = check_mr1(wf, inp, cut_k=1, norm_level="N0", clock_seed=77, backend_factory=bf2, session_factory=sf2)
        assert (r1.killed, r1.diff_fields) == (r2.killed, r2.diff_fields)
        assert r1.killed == 1
        assert "timestamps" in r1.diff_fields
        assert "session_token" in r1.diff_fields
        assert "nonce" in r1.diff_fields
        assert "unordered_tags" in r1.diff_fields

        # Under N3, all Z2 noise must normalize to 0 violations across MR1-MR4
        bf_n3, sf_n3 = make_noisy_factories("Z2", seed=12345)
        assert check_mr1(wf, inp, cut_k=1, norm_level="N3", clock_seed=77, backend_factory=bf_n3, session_factory=sf_n3).killed == 0
        assert check_mr2(wf, inp, cut_chain=[1, 3], norm_level="N3", clock_seed=77, backend_factory=bf_n3, session_factory=sf_n3).killed == 0
        assert check_mr3(wf, inp, cut_k=1, norm_level="N3", clock_seed=77, backend_factory=bf_n3, session_factory=sf_n3).killed == 0
        assert check_mr4(wf, inp, cut_k=3, norm_level="N3", clock_seed=77, backend_factory=bf_n3, session_factory=sf_n3).killed == 0
        assert check_mr5(wf, inp, cut_k=1, norm_level="N3", clock_seed=77, backend_factory=bf_n3, session_factory=sf_n3).killed == 0


def test_run_e4_24_cells_safety_check_and_idempotence(tmp_path: Path) -> None:
    """Running run_e4 twice verifies 24 cells x 400 schedules, 0 N3 false alarms, 0 masked mutants, and idempotence."""
    runs_csv = tmp_path / "runs.csv"
    tables_dir = tmp_path / "tables"
    figs_dir = tmp_path / "figs"
    init_runs_csv(runs_csv)

    dummy_rows = [
        RunRecord("E1", "A", "", "full", "exhaustive", 1, "e1_d", "1", "start", 1, 0, "", "", 0, 0.1, "N3", "Z0"),
        RunRecord("E2", "B", "M03_B", "MR", "S1", 2, "e2_d", "2", "pre-effect", 1, 1, "MR1", "items", 2, 0.2, "N3", "Z0"),
        RunRecord("E3", "B", "M03_B", "MR", "S1", 101, "e3_d", "2", "pre-effect", 1, 1, "MR1", "items", 2, 0.2, "N3", "Z0"),
    ]
    with runs_csv.open("a", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        for rec in dummy_rows:
            writer.writerow(rec.to_row())

    res1 = run_e4(PROJECT_ROOT / "configs" / "freeze.yaml", runs_csv, tables_dir, figs_dir)
    snap1 = {
        name: (tables_dir / name).read_text(encoding="utf-8")
        for name in (
            "e4.csv",
            "e4_stats.csv",
            "e4_safety_check.csv",
            "e4_component_ablation.csv",
            "e4_component_stats.csv",
        )
    }
    with runs_csv.open("r", newline="", encoding="utf-8") as handle:
        rows1 = list(csv.reader(handle))

    res2 = run_e4(PROJECT_ROOT / "configs" / "freeze.yaml", runs_csv, tables_dir, figs_dir)
    snap2 = {
        name: (tables_dir / name).read_text(encoding="utf-8")
        for name in snap1
    }
    with runs_csv.open("r", newline="", encoding="utf-8") as handle:
        rows2 = list(csv.reader(handle))

    assert res1["n_cells"] == 24
    assert res1["n_ablation_cells"] == 48
    assert res1["n_per_wf"] >= 200
    assert snap1 == snap2
    assert len(rows1) == len(rows2) == 1 + 3 + res1["n_records"]
    assert all(len(r) == len(RUNS_CSV_COLUMNS) for r in rows2)
    assert any(r[0] == "E1" and r[6] == "e1_d" for r in rows2[1:])
    assert any(r[0] == "E2" and r[6] == "e2_d" for r in rows2[1:])
    assert any(r[0] == "E3" and r[6] == "e3_d" for r in rows2[1:])

    for cell in res1["cell_rows"]:
        assert cell["n_schedules_a"] >= 200
        assert cell["n_schedules_b"] >= 200
        assert cell["flaky_same_seed_flips"] == 0
        if cell["norm_level"] == "N3":
            assert cell["false_alarms_total"] == 0
            assert cell["wilson_ci_high"] < 0.104
            assert cell["below_dld_10_4_pct"] == 1

    assert len(res1["safety_rows"]) == 102
    assert all(r["n3_killed"] == 1 and r["masked_by_n3"] == 0 for r in res1["safety_rows"])

    pdf_path = figs_dir / "e4_false_alarms.pdf"
    png_path = figs_dir / "e4_false_alarms.png"
    abl_pdf = figs_dir / "e4_component_ablation.pdf"
    abl_png = figs_dir / "e4_component_ablation.png"
    assert pdf_path.exists() and pdf_path.stat().st_size > 1000
    assert png_path.exists() and png_path.stat().st_size > 1000
    assert abl_pdf.exists() and abl_pdf.stat().st_size > 1000
    assert abl_png.exists() and abl_png.stat().st_size > 1000


def test_all_docs_and_code_global_hygiene() -> None:
    """Verify zero personal path leaks across docs/paper and zero wall-clock/global-RNG calls across Python files."""
    checked_files = [
        PROJECT_ROOT / "README.md",
        *sorted((PROJECT_ROOT / "docs").glob("*.md")),
        *sorted((PROJECT_ROOT / "paper").glob("*.tex")),
        *sorted((PROJECT_ROOT / "paper").glob("*.bib")),
    ]
    for file_path in checked_files:
        text = file_path.read_text(encoding="utf-8")
        assert "/Users/" not in text, f"Found /Users/ path in {file_path}"
        assert "/home/" not in text, f"Found /home/ path in {file_path}"

    forbidden_patterns = (
        re.compile(r"datetime\.now\("),
        re.compile(r"\btime\.time\("),
        re.compile(r"\btime\.sleep\("),
        re.compile(r"\brandom\.(?:random|randint|choice|choices|sample|shuffle|uniform|gauss)\("),
    )
    for folder in ("sut", "mr", "gen", "mut", "base", "exp"):
        for py_file in sorted((PROJECT_ROOT / folder).glob("*.py")):
            text = py_file.read_text(encoding="utf-8")
            for pat in forbidden_patterns:
                assert pat.search(text) is None, f"Forbidden call {pat.pattern} in {py_file}"
