"""Tests for mutant operators, 50-input equivalence filter, and B1/B2/B4 baselines."""

from __future__ import annotations

from pathlib import Path
import re

from base.baselines import check_b1_end_to_end, check_b2_dld_style, evaluate_config_on_target
from gen.inputs import generate_inputs
from mr.relations import check_mr1, check_mr2, check_mr3, check_mr4, check_mr5
from mut.filter import get_all_mutants, screen_all_mutants

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def test_no_wall_clock_global_random_or_sut_pollution() -> None:
    """Verify determinism across modules and confirm mut/ does not pollute sut/."""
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

    spec_map = {m.mutant_id: m for m in get_all_mutants()}
    inp_b = generate_inputs("B", 1, seed=20261207 + 2200)[0]
    for mid in ("M16_B", "M04_B"):
        bf, sf = spec_map[mid].make_factories()
        res_b2 = check_b2_dld_style("B", inp_b, cut_k=2, clock_seed=10, backend_factory=bf, session_factory=sf)
        assert res_b2.killed == 0, f"B2 should not inspect server ledger or cross-user hijack for {mid}"


def test_mr_ablation_orthogonality_on_target_mutants() -> None:
    """Dropping MR2, MR3, MR4, or MR5 loses its dedicated mutant classes."""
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
