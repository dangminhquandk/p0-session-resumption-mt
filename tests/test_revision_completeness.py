"""Verification tests covering all revision requirements from Nhanxet2026.12.19.docx."""

from __future__ import annotations

import ast
import csv
from pathlib import Path

import pytest

from base.baselines import check_b1_end_to_end, check_b2_dld_style, check_b5_interrupted_e2e_ref
from exp.schema import validate_freeze_config
from exp.stats import (
    exact_mcnemar_test,
    paired_diff_bootstrap_ci,
    paired_proportion_diff_ci,
)
from gen.inputs import generate_inputs
from gen.schedules import generate_s1_schedules, generate_s2_controlled_schedules
from mr.relations import check_mr1, check_mr2, check_mr3, check_mr4, check_mr5
from mut.independent_oracle import audit_all_mutants_independently

ROOT = Path(__file__).resolve().parent.parent


def test_paired_stats_exactness_and_edge_cases() -> None:
    # b=0, c=0 -> p=1.0
    assert exact_mcnemar_test([1, 0, 1], [1, 0, 1]) == (0, 0, 1.0)
    # 13 vs 0 discordant (matches MR vs B5): two-sided p = 2 * (0.5)^13 = 0.000244140625
    b, c, p = exact_mcnemar_test([1] * 34, [1] * 21 + [0] * 13, alternative="two-sided")
    assert (b, c) == (13, 0)
    assert p == pytest.approx(2.0 * (0.5**13))
    # One-sided greater for 10 vs 0
    _, _, p_gt = exact_mcnemar_test([1] * 10, [0] * 10, alternative="greater")
    assert p_gt == pytest.approx(0.5**10)

    # Newcombe paired CI bounds and zero-diff symmetry
    diff, lo, hi = paired_proportion_diff_ci([1] * 34, [0] * 34)
    assert diff == pytest.approx(1.0)
    assert 0.8 < lo < 1.0 and hi == pytest.approx(1.0)
    diff0, lo0, hi0 = paired_proportion_diff_ci([1] * 20, [1] * 20)
    assert diff0 == 0.0 and lo0 < 0.0 < hi0

    # Deterministic paired bootstrap CI
    m1, bl1, bh1 = paired_diff_bootstrap_ci([2, 3, 4, 5], [1, 1, 2, 2], n_boot=1000, seed=42)
    m2, bl2, bh2 = paired_diff_bootstrap_ci([2, 3, 4, 5], [1, 1, 2, 2], n_boot=1000, seed=42)
    assert (m1, bl1, bh1) == (m2, bl2, bh2)
    assert bl1 <= m1 <= bh1


def test_independent_oracle_has_zero_mr_imports_and_confirms_34_plus_2() -> None:
    oracle_path = ROOT / "mut" / "independent_oracle.py"
    tree = ast.parse(oracle_path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            assert "mr.relations" not in node.module
        elif isinstance(node, ast.Import):
            for alias in node.names:
                assert "mr.relations" not in alias.name

    audit_csv = ROOT / "tables" / "mutants_independent_audit.csv"
    assert audit_csv.is_file()
    rows = list(csv.DictReader(audit_csv.open(encoding="utf-8")))
    assert len(rows) == 36
    faulty = [r for r in rows if r["status"] == "faulty_confirmed"]
    equiv = [r for r in rows if r["status"] == "equivalent_confirmed"]
    assert len(faulty) == 34
    assert {r["mutant_id"] for r in equiv} == {"M02_A_eq", "M18_B_eq"}
    assert all(r["origin_category"] == "pattern_inspired" for r in rows if r["mutant_id"].startswith("P0"))

    # Live quick check via function directly
    res = audit_all_mutants_independently(n_inputs=50, stress_inputs=200, base_seed=20261207)
    assert res["n_faulty"] == 34 and set(res["equivalent_ids"]) == {"M02_A_eq", "M18_B_eq"}


def test_s1_and_s2_controlled_exact_slot_pairing_across_30_seeds() -> None:
    inputs_by_wf = {
        "A": generate_inputs("A", 50, seed=20261207 + 2100),
        "B": generate_inputs("B", 50, seed=20261207 + 2200),
    }
    seeds = [101 * i for i in range(1, 31)]
    for seed in seeds:
        for wf in ("A", "B"):
            s1 = generate_s1_schedules(wf, inputs_by_wf[wf], budget=300, seed=seed)
            s2c = generate_s2_controlled_schedules(wf, inputs_by_wf[wf], budget=300, seed=seed)
            assert len(s1) == len(s2c) == 300
            for a, b in zip(s1, s2c):
                assert a.input_idx == b.input_idx
                assert a.mr_name == b.mr_name
                assert a.n_interrupts == b.n_interrupts
                assert a.clock_seed == b.clock_seed
                assert b.strategy == "S2_ctrl"


def test_cost_accounting_exactness_across_mrs_and_baselines() -> None:
    inp_a = generate_inputs("A", 1, seed=20261207 + 2100)[0]
    m_a = 5 if inp_a["has_dependents"] else 4

    r1 = check_mr1("A", inp_a, cut_k=1, clock_seed=7)
    assert r1.workflow_executions == 2
    assert r1.executed_steps == 2 * m_a
    assert r1.save_ops == 1 and r1.restore_ops == 1 and r1.save_restore_ops == 2

    r2 = check_mr2("A", inp_a, cut_chain=[1, 3], clock_seed=7)
    assert r2.workflow_executions == 2
    assert r2.executed_steps == 2 * m_a
    assert r2.save_ops == 2 and r2.restore_ops == 2

    r3 = check_mr3("A", inp_a, cut_k=1, clock_seed=7)
    assert r3.workflow_executions == 3
    assert r3.executed_steps == 2 * m_a + 1
    assert r3.save_ops == 2 and r3.restore_ops == 3

    r4 = check_mr4("A", inp_a, cut_k=5, clock_seed=7)
    assert r4.workflow_executions == 2
    assert r4.executed_steps == 2 * m_a + 1
    assert r4.save_ops == 1 and r4.restore_ops == 1

    r5 = check_mr5("A", inp_a, cut_k=1, clock_seed=7)
    assert r5.workflow_executions == 2
    assert r5.executed_steps == 2 * m_a
    assert r5.save_ops == 1 and r5.restore_ops == 1

    b1 = check_b1_end_to_end("A", inp_a, clock_seed=7)
    assert b1.workflow_executions == 2 and b1.executed_steps == 2 * m_a and b1.save_restore_ops == 0

    b2 = check_b2_dld_style("A", inp_a, cut_k=1, clock_seed=7)
    assert b2.workflow_executions == 1 and b2.executed_steps == 1 and b2.save_restore_ops == 4

    b5 = check_b5_interrupted_e2e_ref("A", inp_a, cut_chain=[1, 3], clock_seed=7)
    assert b5.workflow_executions == 1 and b5.executed_steps == m_a and b5.save_restore_ops == 4 and b5.killed == 0


def test_e4_102_cell_matrix_and_freeze_hash_intact() -> None:
    safety = list(csv.DictReader((ROOT / "tables" / "e4_safety_check.csv").open(encoding="utf-8")))
    assert len(safety) == 102
    assert {(r["noise_level"]) for r in safety} == {"Z0", "Z1", "Z2"}
    for z in ("Z0", "Z1", "Z2"):
        assert len([r for r in safety if r["noise_level"] == z]) == 34
    assert all(int(r["n3_killed"]) == 1 and int(r["masked_by_n3"]) == 0 for r in safety)

    digest = validate_freeze_config(ROOT / "configs" / "freeze.yaml")
    assert digest == "460ca27545f631aa26823a0edf7d947b5094dd196316839e0336cd19f3e2d6b9"
