"""Milestone 11/12/2026 tests: MR1 equivalence on clean Workflows A and B + strict scope gate."""

from __future__ import annotations

import csv
from pathlib import Path

from exp.check_mr1 import verify_mr1_milestone
from gen.cuts import get_valid_cuts
from gen.inputs import generate_inputs
import mr.relations as mr_relations
from mr.normalize import diff_normalized_obs, normalize_obs
from mr.relations import check_mr1, run_continuous
from sut.base import CONFIG_TO_FLAGS
from sut.reference import reference_observe

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def test_clean_workflows_a_and_b_match_reference_and_pass_mr1_all_cuts() -> None:
    """Clean SUTs match independent reference models and pass MR1 on every valid cut (10 inputs each)."""
    inputs_a = generate_inputs("A", 10, seed=20261207)
    assert any(inp["has_dependents"] for inp in inputs_a)
    assert any(not inp["has_dependents"] for inp in inputs_a)

    for idx, inp in enumerate(inputs_a):
        obs_w, _ = run_continuous("A", inp, clock_seed=idx)
        assert diff_normalized_obs(
            normalize_obs(reference_observe("A", inp), "N3"),
            normalize_obs(obs_w, "N3"),
        ) == []
        cuts = get_valid_cuts("A", inp)
        expected_cuts = 5 if inp["has_dependents"] else 4
        assert len(cuts) == expected_cuts
        for cp in cuts:
            res = check_mr1("A", inp, cp.cut_k, norm_level="N3", clock_seed=100 + idx * 10 + cp.cut_k)
            assert res.killed == 0, res.details
            assert res.diff_fields == []

    inputs_b = generate_inputs("B", 10, seed=20261307)
    for idx, inp in enumerate(inputs_b):
        obs_w, _ = run_continuous("B", inp, clock_seed=idx)
        assert diff_normalized_obs(
            normalize_obs(reference_observe("B", inp), "N3"),
            normalize_obs(obs_w, "N3"),
        ) == []
        cuts = get_valid_cuts("B", inp)
        assert len(cuts) == 3
        for cp in cuts:
            res = check_mr1("B", inp, cp.cut_k, norm_level="N3", clock_seed=200 + idx * 10 + cp.cut_k)
            assert res.killed == 0, res.details
            assert res.diff_fields == []


def test_mr1_non_vacuous_normalization_and_fault_detection() -> None:
    """N0 exposes volatile drift without normalization, and pre-commit -D/-P faults are caught by MR1."""
    for wf in ("A", "B"):
        inp = generate_inputs(wf, 1, seed=20261207)[0]
        first_cut = get_valid_cuts(wf, inp)[0].cut_k

        res_n0 = check_mr1(wf, inp, first_cut, flags=CONFIG_TO_FLAGS["full"], norm_level="N0", clock_seed=7)
        assert res_n0.killed == 1
        assert "timestamps" in res_n0.diff_fields
        assert "session_token" in res_n0.diff_fields
        assert "nonce" in res_n0.diff_fields

        res_no_d = check_mr1(wf, inp, first_cut, flags=CONFIG_TO_FLAGS["-D"], norm_level="N3", clock_seed=7)
        assert res_no_d.killed == 1

        res_no_p = check_mr1(wf, inp, first_cut, flags=CONFIG_TO_FLAGS["-P"], norm_level="N3", clock_seed=7)
        assert res_no_p.killed == 1


def test_milestone_1112_runner_passes() -> None:
    """CLI verification runner verify_mr1_milestone passes with 0 violations."""
    assert verify_mr1_milestone(PROJECT_ROOT / "configs" / "default.yaml") == 0


def test_strict_deadline_1112_scope_boundary() -> None:
    """Ensure no post-11/12 artifacts (MR2-MR5, freeze.yaml, mutants, baselines, CSV rows) exist."""
    for forbidden_attr in (
        "check_mr2",
        "check_mr3",
        "check_mr4",
        "check_mr5",
        "check_idempotence",
        "is_mr5_applicable",
        "reorder_boundary_snapshot",
    ):
        assert not hasattr(mr_relations, forbidden_attr), f"Out-of-scope symbol {forbidden_attr} found"

    assert not (PROJECT_ROOT / "configs" / "freeze.yaml").exists()
    assert not (PROJECT_ROOT / "paper").exists()

    with (PROJECT_ROOT / "data" / "runs.csv").open("r", newline="", encoding="utf-8") as handle:
        rows = list(csv.reader(handle))
    assert len(rows) == 1

    assert [p.name for p in sorted((PROJECT_ROOT / "mut").glob("*.py"))] == ["__init__.py"]
    assert [p.name for p in sorted((PROJECT_ROOT / "base").glob("*.py"))] == ["__init__.py"]
    assert list((PROJECT_ROOT / "tables").glob("*.csv")) == []
    assert list((PROJECT_ROOT / "figs").glob("*.png")) == []
