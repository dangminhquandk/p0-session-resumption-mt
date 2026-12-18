"""Comprehensive automated test suite for Experiment E3 (RQ3)."""

from __future__ import annotations

import csv
from pathlib import Path
import re
import statistics

import pytest
import yaml

from base.baselines import execute_mr_schedule
from exp.e3 import compute_normalized_auc, run_e3
from exp.schema import RUNS_CSV_COLUMNS, RunRecord, init_runs_csv, validate_freeze_config
from gen.cuts import validate_cuts_against_config
from gen.inputs import generate_inputs
from gen.schedules import generate_s2_schedules

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def test_freeze_yaml_schema_and_locked_parameters() -> None:
    """Verify configs/freeze.yaml exists, passes cut validation, and locks E3 parameters."""
    freeze_path = PROJECT_ROOT / "configs" / "freeze.yaml"
    assert freeze_path.exists(), "configs/freeze.yaml must exist for E3"
    cfg = yaml.safe_load(freeze_path.read_text(encoding="utf-8"))
    assert cfg["frozen"] is True
    assert cfg["e3_budget_per_mutant"] == 300
    assert cfg["e3_seeds"] == [101, 202, 303, 404, 505]
    assert cfg["e3_checkpoints"] == [10, 25, 50, 100, 300]
    assert cfg["statistics"]["a12_threshold"] == pytest.approx(0.64)
    assert cfg["statistics"]["a12_trend_threshold"] == pytest.approx(0.56)
    assert len(cfg["e3_sensitivity_seeds"]) == 30
    assert len(set(cfg["e3_sensitivity_seeds"])) == 30
    assert cfg["e3_sensitivity_seeds"][:5] == [101, 202, 303, 404, 505]
    validate_cuts_against_config(cfg)
    assert len(validate_freeze_config(freeze_path)) == 64


def test_s2_generator_determinism_distribution_and_golden_zero_false_alarms() -> None:
    """Verify S2 random-cut generator is deterministic, covers 1..3 interrupts, and yields 0 false alarms."""
    for wf_idx, wf in enumerate(("A", "B")):
        inputs = generate_inputs(wf, 10, seed=20261207 + wf_idx * 100)
        s_a = generate_s2_schedules(wf, inputs, budget=60, seed=101)
        s_b = generate_s2_schedules(wf, inputs, budget=60, seed=101)
        assert s_a == s_b
        assert len(s_a) == 60
        assert {sc.n_interrupts for sc in s_a} == {1, 2, 3}
        for sc in s_a:
            assert sc.strategy == "S2"
            assert list(sc.cut_chain) == sorted(sc.cut_chain)
            if sc.n_interrupts == 1:
                assert sc.mr_name in ("MR1", "MR3", "MR4", "MR5")
                assert len(sc.cut_chain) == 1
            else:
                assert sc.mr_name == "MR2"
                assert len(sc.cut_chain) == sc.n_interrupts
            assert execute_mr_schedule(sc, norm_level="N3").killed == 0


def test_compute_normalized_auc_bounds_and_linearity() -> None:
    """Verify normalized trapezoidal AUC bounds and linearity across checkpoints."""
    cps = [10, 25, 50, 100, 300]
    assert compute_normalized_auc([0.0, 0.0, 0.0, 0.0, 0.0], cps, 300) == 0.0
    assert compute_normalized_auc([1.0, 1.0, 1.0, 1.0, 1.0], cps, 300) == pytest.approx(295.0 / 300.0)

    c1 = [0.5, 0.8, 1.0, 1.0, 1.0]
    c2 = [0.2, 0.6, 0.9, 1.0, 1.0]
    c_mean = [statistics.mean((a, b)) for a, b in zip(c1, c2)]
    auc_mean_curves = compute_normalized_auc(c_mean, cps, 300)
    mean_aucs = statistics.mean((compute_normalized_auc(c1, cps, 300), compute_normalized_auc(c2, cps, 300)))
    assert auc_mean_curves == pytest.approx(mean_aucs)


def test_run_e3_monotonicity_idempotence_and_preserves_e1_e2(tmp_path: Path) -> None:
    """Running run_e3 twice preserves E1/E2 rows, keeps curves monotonic, and yields identical CSVs."""
    runs_csv = tmp_path / "runs.csv"
    tables_dir = tmp_path / "tables"
    figs_dir = tmp_path / "figs"
    init_runs_csv(runs_csv)

    dummy_rows = [
        RunRecord(
            exp="E1",
            workflow="A",
            mutant_id="",
            config="full",
            strategy="exhaustive",
            seed=20261207,
            schedule_id="e1_dummy",
            cut_k="1",
            cut_class="start",
            n_interrupts=1,
            killed=0,
            mr_violated="",
            diff_fields="",
            runs_to_kill=0,
            time_ms=0.1,
            norm_level="N3",
            noise_level="Z0",
        ),
        RunRecord(
            exp="E2",
            workflow="B",
            mutant_id="M03_B",
            config="MR",
            strategy="S1",
            seed=20261407,
            schedule_id="e2_dummy",
            cut_k="2",
            cut_class="pre-effect",
            n_interrupts=1,
            killed=1,
            mr_violated="MR1",
            diff_fields="items",
            runs_to_kill=2,
            time_ms=0.2,
            norm_level="N3",
            noise_level="Z0",
        ),
    ]
    with runs_csv.open("a", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        for rec in dummy_rows:
            writer.writerow(rec.to_row())

    res1 = run_e3(PROJECT_ROOT / "configs" / "freeze.yaml", runs_csv, tables_dir, figs_dir)
    snap1 = {
        name: (tables_dir / name).read_text(encoding="utf-8")
        for name in (
            "e3.csv",
            "e3_by_mutant.csv",
            "e3_stats.csv",
            "e3_sensitivity_30seeds.csv",
            "e3_sensitivity_by_mutant.csv",
            "e3_sensitivity_by_seed.csv",
            "e3_sensitivity_stats.csv",
        )
    }
    with runs_csv.open("r", newline="", encoding="utf-8") as handle:
        rows1 = list(csv.reader(handle))

    res2 = run_e3(PROJECT_ROOT / "configs" / "freeze.yaml", runs_csv, tables_dir, figs_dir)
    snap2 = {
        name: (tables_dir / name).read_text(encoding="utf-8")
        for name in snap1
    }
    with runs_csv.open("r", newline="", encoding="utf-8") as handle:
        rows2 = list(csv.reader(handle))

    assert res1["n_valid_mutants"] == res2["n_valid_mutants"] >= 20
    assert snap1 == snap2
    assert len(rows1) == len(rows2) == 1 + 2 + res1["n_records"]
    assert all(len(r) == len(RUNS_CSV_COLUMNS) for r in rows2)
    assert any(r[0] == "E1" and r[6] == "e1_dummy" for r in rows2[1:])
    assert any(r[0] == "E2" and r[6] == "e2_dummy" for r in rows2[1:])

    for r in res1["summary_rows"] + res1["by_mutant_rows"]:
        vals = [r["kr_10"], r["kr_25"], r["kr_50"], r["kr_100"], r["kr_300"]]
        assert vals == sorted(vals), f"Non-monotonic curve in {r}"

    pdf_path = figs_dir / "e3_kill_curve.pdf"
    png_path = figs_dir / "e3_kill_curve.png"
    assert pdf_path.exists() and pdf_path.stat().st_size > 1000
    assert png_path.exists() and png_path.stat().st_size > 1000


def test_e3_docs_and_code_hygiene() -> None:
    """Verify E3 docs have no /Users/ paths and all code modules remain wall-clock/RNG clean."""
    for md_path in (
        PROJECT_ROOT / "README.md",
        PROJECT_ROOT / "docs" / "E3_Results_Summary.md",
        PROJECT_ROOT / "docs" / "E3_Giai_Thich_Chi_Tiet.md",
    ):
        text = md_path.read_text(encoding="utf-8")
        assert "/Users/" not in text, f"Found /Users/ path in {md_path}"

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
