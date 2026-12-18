"""Comprehensive automated test suite for Experiment E2 (RQ2)."""

from __future__ import annotations

import csv
import math
from pathlib import Path
import re

import pytest

from base.baselines import check_b1_end_to_end, check_b2_dld_style, evaluate_config_on_target
from exp.e2 import run_e2
from exp.schema import RUNS_CSV_COLUMNS, RunRecord, init_runs_csv
from exp.stats import (
    holm_step_down,
    two_proportion_z_test,
    vargha_delaney_a12,
    wilcoxon_paired,
    wilson_ci,
)
from gen.inputs import generate_inputs
from mr.relations import check_mr1, check_mr2, check_mr3, check_mr4, check_mr5
from mut.filter import get_all_mutants, screen_all_mutants

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def test_stats_functions_accuracy_and_edge_cases() -> None:
    """Verify exactness of A12, paired Wilcoxon, Holm step-down, Wilson CI, and two-proportion z-test."""
    assert vargha_delaney_a12([1, 1, 1], [0, 0, 0]) == 1.0
    assert vargha_delaney_a12([1, 0], [1, 0]) == 0.5
    assert vargha_delaney_a12([3, 1], [2, 1]) == pytest.approx(0.625)
    with pytest.raises(ValueError):
        vargha_delaney_a12([], [1])

    stat_eq, p_eq = wilcoxon_paired([1.0, 2.0, 3.0], [1.0, 2.0, 3.0])
    assert (stat_eq, p_eq) == (0.0, 1.0)
    with pytest.raises(ValueError):
        wilcoxon_paired([1.0], [1.0, 2.0])

    adj = holm_step_down([0.04, 0.01, 0.03])
    assert adj == pytest.approx([0.06, 0.03, 0.06])
    assert holm_step_down([]) == []

    lo0, hi0 = wilson_ci(0, 200)
    assert lo0 == 0.0
    assert 0.0 < hi0 < 0.03
    lo1, hi1 = wilson_ci(200, 200)
    assert 0.97 < lo1 < 1.0
    assert hi1 == pytest.approx(1.0)

    z0, p0 = two_proportion_z_test(0, 200, 0, 200)
    assert (z0, p0) == (0.0, 1.0)
    z_diff, p_diff = two_proportion_z_test(50, 200, 5, 200, alternative="greater")
    assert z_diff > 5.0
    assert p_diff < 1e-6


def test_no_wall_clock_global_random_or_sut_pollution() -> None:
    """Verify determinism across all code modules and confirm mut/ does not pollute sut/."""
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

    for sut_file in sorted((PROJECT_ROOT / "sut").glob("*.py")):
        text = sut_file.read_text(encoding="utf-8")
        assert "mut." not in text and "from mut" not in text, f"sut/ must stay clean: {sut_file}"


def test_mutant_pool_and_50_input_equivalent_filter(tmp_path: Path) -> None:
    """Verify 36-mutant pool, >=20 non-equivalent survival, and witness replayability."""
    pool = get_all_mutants()
    assert len(pool) == 36
    manifest_csv = tmp_path / "mutants_manifest.csv"
    manifest_rows, valid_mutants = screen_all_mutants(
        pool,
        n_inputs=50,
        base_seed=20261207,
        norm_level="N3",
        manifest_out=manifest_csv,
    )
    assert len(manifest_rows) == 36
    assert len(valid_mutants) >= 20
    removed = [r.mutant_id for r in manifest_rows if r.valid == 0]
    assert set(removed) == {"M02_A_eq", "M18_B_eq"}
    assert manifest_csv.exists()

    inputs_by_wf = {
        "A": generate_inputs("A", 50, seed=20261207 + 5100),
        "B": generate_inputs("B", 50, seed=20261207 + 5200),
    }
    spec_by_id = {m.mutant_id: m for m in valid_mutants}
    for row in manifest_rows:
        if row.valid != 1:
            continue
        spec = spec_by_id[row.mutant_id]
        bf, sf = spec.make_factories()
        inp_idx = int(row.witness_input_idx)
        inp = inputs_by_wf[spec.workflow][inp_idx]
        seed = 20261207 + 6000 + inp_idx * 17
        if row.witness_check == "B1":
            res = check_b1_end_to_end(spec.workflow, inp, clock_seed=seed, mutant_backend_factory=bf, mutant_session_factory=sf)
        elif row.witness_check == "MR1":
            k = int(row.witness_cuts)
            res = check_mr1(spec.workflow, inp, k, clock_seed=seed + k, backend_factory=bf, session_factory=sf)
        elif row.witness_check == "MR3":
            k = int(row.witness_cuts)
            res = check_mr3(spec.workflow, inp, k, clock_seed=seed + k, backend_factory=bf, session_factory=sf)
        elif row.witness_check == "MR4":
            k = int(row.witness_cuts)
            res = check_mr4(spec.workflow, inp, k, clock_seed=seed + k, backend_factory=bf, session_factory=sf)
        elif row.witness_check == "MR5":
            k = int(row.witness_cuts)
            res = check_mr5(spec.workflow, inp, k, clock_seed=seed + k, backend_factory=bf, session_factory=sf)
        elif row.witness_check == "MR2":
            chain = [int(x) for x in row.witness_cuts.split(",")]
            res = check_mr2(spec.workflow, inp, chain, clock_seed=seed + chain[0] * 10 + chain[1], backend_factory=bf, session_factory=sf)
        else:
            raise AssertionError(f"Unexpected witness_check={row.witness_check!r}")
        assert res.killed == 1, f"Witness replay failed for {row.mutant_id}"


def test_golden_zero_false_alarms_and_b2_surface_ui_semantics() -> None:
    """Verify 0 false alarms on golden A & B and confirm B2 inspects only surface UI."""
    for wf_idx, wf in enumerate(("A", "B")):
        inputs = generate_inputs(wf, 10, seed=20261207 + wf_idx * 100)
        for cfg in ("MR", "B1", "B2", "B4"):
            out = evaluate_config_on_target(cfg, wf, inputs, budget=60, seed=20261207 + wf_idx * 100)
            assert out.killed == 0, f"Golden false alarm on wf={wf}, cfg={cfg}: {out}"

    # Verify B2 misses server-only ledger orphan (M16_B) and cross-user restore (M04_B)
    spec_map = {m.mutant_id: m for m in get_all_mutants()}
    inp_b = generate_inputs("B", 1, seed=20261207 + 2200)[0]
    for mid in ("M16_B", "M04_B"):
        bf, sf = spec_map[mid].make_factories()
        res_b2 = check_b2_dld_style("B", inp_b, cut_k=2, clock_seed=10, backend_factory=bf, session_factory=sf)
        assert res_b2.killed == 0, f"B2 should not inspect server ledger or cross-user hijack for {mid}"


def test_mr_ablation_orthogonality_on_target_mutants() -> None:
    """Dropping MR2, MR3, or MR4 must lose their dedicated mutant classes."""
    spec_map = {m.mutant_id: m for m in get_all_mutants()}
    inputs_a = generate_inputs("A", 20, seed=20261207 + 2100)
    inputs_b = generate_inputs("B", 20, seed=20261207 + 2200)

    def _run(mid: str, cfg: str) -> int:
        spec = spec_map[mid]
        bf, sf = spec.make_factories()
        inps = inputs_a if spec.workflow == "A" else inputs_b
        return evaluate_config_on_target(cfg, spec.workflow, inps, budget=300, seed=20261207, backend_factory=bf, session_factory=sf).killed

    for mid in ("M13_B", "M21_A", "P06"):
        assert _run(mid, "MR") == 1
        assert _run(mid, "MR_no_MR2") == 0

    for mid in ("M04_A", "M04_B", "M06_A", "M06_B"):
        assert _run(mid, "MR") == 1
        assert _run(mid, "MR_no_MR3") == 0

    for mid in ("M05_A", "M05_B", "M11_A", "M11_B", "M12_A", "M12_B", "P02", "P05"):
        assert _run(mid, "MR") == 1
        assert _run(mid, "MR_no_MR4") == 0

    assert _run("M15_A", "MR") == 1
    assert _run("M15_A", "MR_no_MR5") == 0


def test_run_e2_idempotent_and_preserves_e1_rows(tmp_path: Path) -> None:
    """Running run_e2 twice yields identical CSVs, valid PDF/PNG, and preserves non-E2 rows."""
    runs_csv = tmp_path / "runs.csv"
    tables_dir = tmp_path / "tables"
    figs_dir = tmp_path / "figs"
    init_runs_csv(runs_csv)

    dummy_e1 = RunRecord(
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
    )
    with runs_csv.open("a", newline="", encoding="utf-8") as handle:
        csv.writer(handle).writerow(dummy_e1.to_row())

    res1 = run_e2(PROJECT_ROOT / "configs" / "default.yaml", runs_csv, tables_dir, figs_dir)
    snap1 = {
        name: (tables_dir / name).read_text(encoding="utf-8")
        for name in (
            "mutants_manifest.csv",
            "e2_overall.csv",
            "e2_by_class.csv",
            "e2_kill_matrix.csv",
            "e2_localization.csv",
            "e2_mr_ablation.csv",
            "e2_stats.csv",
        )
    }
    with runs_csv.open("r", newline="", encoding="utf-8") as handle:
        rows1 = list(csv.reader(handle))

    res2 = run_e2(PROJECT_ROOT / "configs" / "default.yaml", runs_csv, tables_dir, figs_dir)
    snap2 = {
        name: (tables_dir / name).read_text(encoding="utf-8")
        for name in snap1
    }
    with runs_csv.open("r", newline="", encoding="utf-8") as handle:
        rows2 = list(csv.reader(handle))

    assert res1["n_valid_mutants"] == res2["n_valid_mutants"] >= 20
    assert all(r["domain_localized"] == 1 and r["n_diff_fields"] >= 1 for r in res1["localization_rows"])
    assert snap1 == snap2
    assert len(rows1) == len(rows2) == 1 + 1 + res1["n_records"]
    assert all(len(r) == len(RUNS_CSV_COLUMNS) for r in rows2)
    assert any(r[0] == "E1" and r[6] == "e1_dummy" for r in rows2[1:])

    pdf_path = figs_dir / "e2_kill_by_class.pdf"
    png_path = figs_dir / "e2_kill_by_class.png"
    assert pdf_path.exists() and pdf_path.stat().st_size > 1000
    assert png_path.exists() and png_path.stat().st_size > 1000


def test_e2_docs_have_no_personal_absolute_paths() -> None:
    """Verify markdown docs for E2 contain no personal /Users/ machine paths."""
    for md_path in (
        PROJECT_ROOT / "README.md",
        PROJECT_ROOT / "docs" / "E2_Results_Summary.md",
        PROJECT_ROOT / "docs" / "E2_Giai_Thich_Chi_Tiet.md",
    ):
        text = md_path.read_text(encoding="utf-8")
        assert "/Users/" not in text, f"Found /Users/ path in {md_path}"
