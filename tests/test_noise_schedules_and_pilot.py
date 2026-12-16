"""Tests for S1/S2 schedules, Z0-Z2 noise injector, statistical helpers, and 17/12 pilot."""

from __future__ import annotations

from pathlib import Path

import pytest

from exp.pilot import run_pilot
from exp.stats import (
    holm_step_down,
    two_proportion_z_test,
    vargha_delaney_a12,
    wilcoxon_paired,
    wilson_ci,
)
from gen.inputs import generate_inputs
from gen.schedules import generate_s1_schedules, generate_s2_schedules
from mr.noise import make_noisy_factories
from mr.relations import check_mr1, check_mr2, check_mr3, check_mr4, check_mr5

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def test_s1_and_s2_schedule_properties() -> None:
    """Verify S1 covers all cut classes and S2 samples 1-3 interrupts deterministically."""
    inputs_a = generate_inputs("A", 10, seed=20261207)
    s1 = generate_s1_schedules("A", inputs_a, budget=40, seed=101)
    s2_1 = generate_s2_schedules("A", inputs_a, budget=40, seed=101)
    s2_2 = generate_s2_schedules("A", inputs_a, budget=40, seed=101)

    assert len(s1) == 40
    assert len(s2_1) == 40
    assert s2_1 == s2_2
    assert {"start", "middle", "pre-effect", "post-commit"}.issubset({sc.cut_class for sc in s1[:8]})
    assert all(1 <= sc.n_interrupts <= 3 for sc in s2_1)


def test_noise_injector_determinism_and_z2_mechanisms() -> None:
    """Verify Z0-Z2 are deterministic, Z2 triggers N0 drift, and N3 eliminates false alarms."""
    for wf_idx, wf in enumerate(("A", "B")):
        inp = generate_inputs(wf, 1, seed=20261207 + wf_idx * 100)[0]
        bf_a, sf_a = make_noisy_factories("Z2", seed=999 + wf_idx)
        bf_b, sf_b = make_noisy_factories("Z2", seed=999 + wf_idx)

        res1 = check_mr1(wf, inp, 1, norm_level="N0", clock_seed=5, backend_factory=bf_a, session_factory=sf_a)
        res2 = check_mr1(wf, inp, 1, norm_level="N0", clock_seed=5, backend_factory=bf_b, session_factory=sf_b)
        assert res1.killed == 1
        assert res1.diff_fields == res2.diff_fields

        for checker in (check_mr1, check_mr3, check_mr4, check_mr5):
            bf_c, sf_c = make_noisy_factories("Z2", seed=777 + wf_idx)
            res_n3 = checker(wf, inp, 1, norm_level="N3", clock_seed=5, backend_factory=bf_c, session_factory=sf_c)
            assert res_n3.killed == 0, f"False alarm on clean {wf} under Z2/N3: {res_n3}"

        bf_d, sf_d = make_noisy_factories("Z2", seed=777 + wf_idx)
        assert check_mr2(wf, inp, [1, 2 if wf == "B" else 3], norm_level="N3", clock_seed=5, backend_factory=bf_d, session_factory=sf_d).killed == 0


def test_stats_helpers_accuracy() -> None:
    """Verify A12, paired Wilcoxon, Holm step-down, Wilson CI, and z-test."""
    assert vargha_delaney_a12([1, 1, 1], [0, 0, 0]) == 1.0
    assert vargha_delaney_a12([1, 0], [1, 0]) == 0.5
    assert vargha_delaney_a12([3, 1], [2, 1]) == pytest.approx(0.625)

    stat_eq, p_eq = wilcoxon_paired([1.0, 2.0, 3.0], [1.0, 2.0, 3.0])
    assert (stat_eq, p_eq) == (0.0, 1.0)
    assert holm_step_down([0.01, 0.04, 0.03]) == pytest.approx([0.03, 0.06, 0.06])

    lo, hi = wilson_ci(0, 200)
    assert 0.0 <= lo < hi < 0.03
    z, p_z = two_proportion_z_test(200, 200, 0, 200)
    assert z > 10.0 and p_z < 1e-10


def test_pilot_runner_5_mutants(tmp_path: Path) -> None:
    """Verify 5-mutant pilot completes cleanly and estimates effect sizes."""
    out_csv = tmp_path / "pilot_5_mutants.csv"
    summary = run_pilot(PROJECT_ROOT / "configs" / "default.yaml", out_csv)
    assert summary["n_mutants"] == 5
    assert out_csv.exists()
    assert summary["a12_mr_vs_b1"] > 0.5
    assert summary["a12_mr_vs_b2"] > 0.5
    assert summary["noise_check"]["Z2"][1] == 0
