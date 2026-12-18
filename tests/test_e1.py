"""Comprehensive automated test suite for Experiment E1 (RQ1)."""

from __future__ import annotations

import csv
from pathlib import Path
import re

import pytest
import yaml

from exp.e1 import run_e1
from exp.e1_stress import run_stress_loop
from exp.schema import RUNS_CSV_COLUMNS, RunRecord, init_runs_csv
from gen.cuts import get_valid_cuts, validate_cuts_against_config
from gen.inputs import generate_inputs
from mr.normalize import diff_normalized_obs, normalize_obs
from mr.relations import (
    check_idempotence,
    check_mr1,
    check_mr2,
    check_mr3,
    check_mr4,
    check_mr5,
    run_continuous,
)
from sut import create_backend, create_session
from sut.base import CONFIG_TO_FLAGS
from sut.clock import FakeClock

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def test_no_wall_clock_or_global_random_in_sut_mr_gen() -> None:
    """Verify SUT, MR, and Generator modules never call datetime.now(), time.time(), or time.sleep()."""
    forbidden_patterns = (
        re.compile(r"datetime\.now\("),
        re.compile(r"\btime\.time\("),
        re.compile(r"\btime\.sleep\("),
    )
    for folder in ("sut", "mr", "gen"):
        for py_file in sorted((PROJECT_ROOT / folder).glob("*.py")):
            text = py_file.read_text(encoding="utf-8")
            for pat in forbidden_patterns:
                assert pat.search(text) is None, f"Forbidden call {pat.pattern} in {py_file}"


def test_empty_ids_not_mapped_to_canonical_id() -> None:
    """Verify _IdCanonicalizer preserves empty strings and None without colliding with real IDs."""
    obs_empty = {"record_id": "", "order_id": "", "invoice_no": "", "submission_ids": [""]}
    obs_real = {"record_id": "rec_0001", "order_id": "ord_0001", "invoice_no": "inv_0001", "submission_ids": ["rec_0001"]}
    norm_empty = normalize_obs(obs_empty, "N3")
    norm_real = normalize_obs(obs_real, "N3")

    assert norm_empty["record_id"] == ""
    assert norm_empty["order_id"] == ""
    assert norm_empty["invoice_no"] == ""
    assert norm_empty["submission_ids"] == [""]
    assert norm_real["order_id"] == "id_0"
    assert norm_real["record_id"] == "id_1"
    assert norm_real["submission_ids"] == ["id_1"]
    assert norm_real["invoice_no"] == "inv_0"
    assert norm_empty != norm_real


def test_workflow_b_seed_state_respected_by_create_backend() -> None:
    """Verify create_backend('B', ...) loads exact seed_state balances and full inventory catalog."""
    inp = generate_inputs("B", 1, seed=20261307)[0]
    clock = FakeClock()
    ledger = create_backend("B", inp, clock)

    seed_cust = inp["seed_state"]["customers"][0]
    seed_inv = inp["seed_state"]["inventory"]
    wh_id = inp["steps"][1]["warehouse_id"]

    snap = ledger.get_snapshot(seed_cust["customer_id"], wh_id)
    assert snap["customer"] is not None
    assert snap["customer"]["balance"] == float(seed_cust["balance"])
    assert len(snap["inventory"]) == len(seed_inv)
    for item in seed_inv:
        assert snap["inventory"][item["item_id"]]["stock"] == int(item["stock"])


def test_n0_vs_n3_normalization_on_b_full() -> None:
    """Raw N0 observations diverge on volatile tokens/timestamps after restore, while N3 matches."""
    for wf in ("A", "B"):
        inp = generate_inputs(wf, 1, seed=20261207)[0]
        cut_k = get_valid_cuts(wf, inp)[0].cut_k

        res_n0 = check_mr1(wf, inp, cut_k, flags=CONFIG_TO_FLAGS["full"], norm_level="N0", clock_seed=7)
        assert res_n0.killed == 1
        assert "session_token" in res_n0.diff_fields
        assert "nonce" in res_n0.diff_fields
        assert "timestamps" in res_n0.diff_fields

        res_n2 = check_mr1(wf, inp, cut_k, flags=CONFIG_TO_FLAGS["full"], norm_level="N2", clock_seed=7)
        assert res_n2.killed == 1
        assert "timestamps" not in res_n2.diff_fields
        assert "session_token" in res_n2.diff_fields

        res_n3 = check_mr1(wf, inp, cut_k, flags=CONFIG_TO_FLAGS["full"], norm_level="N3", clock_seed=7)
        assert res_n3.killed == 0
        assert res_n3.diff_fields == []


def test_json_boundary_isolation_and_structural_vs_buffered_sizes() -> None:
    """Verify save() isolates JSON references and save_all_structural() excludes transient buffers."""
    inp_a = generate_inputs("A", 1, seed=20261207)[0]
    clock_a = FakeClock()
    backend_a = create_backend("A", inp_a, clock_a)
    sess_a = create_session("A", backend_a, clock_a, inp_a["user_id"], inp_a["device_id"], 0)
    for step_idx in (1, 3) if not inp_a["has_dependents"] else (1, 2, 3):
        sess_a.run_step(step_idx, inp_a["steps"][step_idx])

    snap = sess_a.save(3, CONFIG_TO_FLAGS["full"])
    assert set(snap.keys()) == {"I", "D", "P", "R"}
    snap["D"]["full_name"] = "MUTATED_EXTERNAL"
    assert sess_a.full_name != "MUTATED_EXTERNAL"

    struct_a = sess_a.save_all_structural()
    buf_a = sess_a.save_all()
    assert "raw_attachment_buffer" not in struct_a["ui_buffers"]
    assert "raw_attachment_buffer" in buf_a["ui_buffers"]
    assert sess_a.serialized_size_bytes(snap) < sess_a.serialized_size_bytes(struct_a) < sess_a.serialized_size_bytes(buf_a)

    inp_b = generate_inputs("B", 1, seed=20261307)[0]
    clock_b = FakeClock()
    backend_b = create_backend("B", inp_b, clock_b)
    sess_b = create_session("B", backend_b, clock_b, inp_b["user_id"], inp_b["device_id"], 0)
    sess_b.run_step(1, inp_b["steps"][1])
    struct_b = sess_b.save_all_structural()
    buf_b = sess_b.save_all()
    assert "warehouse_inventory_view" not in struct_b["ui_buffers"]
    assert "warehouse_inventory_view" in buf_b["ui_buffers"]
    assert sess_b.serialized_size_bytes(sess_b.save(1)) < sess_b.serialized_size_bytes(struct_b) < sess_b.serialized_size_bytes(buf_b)


def test_b_full_satisfies_mr1_to_mr4_and_idempotence() -> None:
    """All inputs and valid cuts pass MR1, Idempotence, MR2, MR3, and MR4 under B_full."""
    for wf_idx, wf in enumerate(("A", "B")):
        inputs = generate_inputs(wf, 5, seed=20261207 + wf_idx * 100)
        for inp_idx, inp in enumerate(inputs):
            cuts = get_valid_cuts(wf, inp)
            for cp in cuts:
                seed = 100 + inp_idx * 10 + cp.cut_k
                assert check_mr1(wf, inp, cp.cut_k, clock_seed=seed).killed == 0
                assert check_idempotence(wf, inp, cp.cut_k, clock_seed=seed).killed == 0
                assert check_mr3(wf, inp, cp.cut_k, clock_seed=seed).killed == 0
                assert check_mr4(wf, inp, cp.cut_k, clock_seed=seed).killed == 0
                assert check_mr5(wf, inp, cp.cut_k, clock_seed=seed).killed == 0

            cut_ids = [c.cut_k for c in cuts]
            assert check_mr2(wf, inp, cut_ids[:2], clock_seed=200 + inp_idx).killed == 0
            if len(cut_ids) >= 3:
                assert check_mr2(wf, inp, cut_ids[:3], clock_seed=300 + inp_idx).killed == 0


def test_orthogonal_mr_separation_no_fault_stealing() -> None:
    """MR1 must NOT steal -I or -R faults; MR3 catches -I via cross-user hijack and MR4 catches -R via replay."""
    for wf in ("A", "B"):
        inp = generate_inputs(wf, 1, seed=20261207)[0]
        cuts = get_valid_cuts(wf, inp)
        first_cut = cuts[0].cut_k
        post_cut = cuts[-1].cut_k

        # -I: MR1 and MR5 pass for same-user, MR3 fails specifically on cross_user_restore_allowed
        res_i_mr1 = check_mr1(wf, inp, first_cut, flags=CONFIG_TO_FLAGS["-I"], clock_seed=42)
        res_i_mr3 = check_mr3(wf, inp, first_cut, flags=CONFIG_TO_FLAGS["-I"], clock_seed=42)
        res_i_mr5 = check_mr5(wf, inp, first_cut, flags=CONFIG_TO_FLAGS["-I"], clock_seed=42)
        assert res_i_mr1.killed == 0
        assert res_i_mr5.killed == 0
        assert res_i_mr3.killed == 1
        assert res_i_mr3.diff_fields == ["cross_user_restore_allowed"]

        # -R: MR1, MR3, and MR5 pass at post-commit, MR4 fails strictly on replay_effect
        res_r_mr1 = check_mr1(wf, inp, post_cut, flags=CONFIG_TO_FLAGS["-R"], clock_seed=42)
        res_r_mr3 = check_mr3(wf, inp, post_cut, flags=CONFIG_TO_FLAGS["-R"], clock_seed=42)
        res_r_mr4 = check_mr4(wf, inp, post_cut, flags=CONFIG_TO_FLAGS["-R"], clock_seed=42)
        res_r_mr5 = check_mr5(wf, inp, post_cut, flags=CONFIG_TO_FLAGS["-R"], clock_seed=42)
        assert res_r_mr1.killed == 0
        assert res_r_mr3.killed == 0
        assert res_r_mr5.killed == 0
        assert res_r_mr4.killed == 1

        # -D at post-commit: DB/Store already persisted, so observe() matches (killed == 0),
        # while pre-commit -D is caught by MR1.
        res_d_post = check_mr1(wf, inp, post_cut, flags=CONFIG_TO_FLAGS["-D"], clock_seed=42)
        res_d_pre = check_mr1(wf, inp, first_cut, flags=CONFIG_TO_FLAGS["-D"], clock_seed=42)
        assert res_d_post.killed == 0
        assert res_d_pre.killed == 1


def test_observe_reads_persisted_store_while_surface_ui_reflects_ram() -> None:
    """Under post-commit -D ablation, persisted observe() stays intact while observe_surface_ui() exposes UI loss."""
    inp = generate_inputs("A", 1, seed=20261207)[0]
    clock = FakeClock()
    backend = create_backend("A", inp, clock)
    pre = create_session("A", backend, clock, inp["user_id"], inp["device_id"], 0)
    steps = (1, 2, 3, 4, 5) if inp["has_dependents"] else (1, 3, 4, 5)
    for s in steps:
        pre.run_step(s, inp["steps"][s])

    snap_no_d = pre.save(5, CONFIG_TO_FLAGS["-D"])
    post = create_session("A", backend, clock, inp["user_id"], inp["device_id"], 1)
    assert post.restore(snap_no_d, inp["user_id"], inp["device_id"]) is True

    assert post.observe()["final_record"]["personal_info"]["full_name"] == inp["steps"][1]["full_name"]
    assert post.observe_surface_ui()["personal_info"]["full_name"] == ""


def test_run_e1_idempotent_and_preserves_other_experiments(tmp_path: Path) -> None:
    """Running run_e1 twice yields identical tables and preserves non-E1 rows in runs.csv."""
    runs_csv = tmp_path / "runs.csv"
    tables_dir = tmp_path / "tables"
    init_runs_csv(runs_csv)

    dummy_e2 = RunRecord(
        exp="E2",
        workflow="A",
        mutant_id="M01_1",
        config="MR",
        strategy="S1",
        seed=123,
        schedule_id="e2_dummy",
        cut_k="1",
        cut_class="start",
        n_interrupts=1,
        killed=1,
        mr_violated="MR1",
        diff_fields="personal_info",
        runs_to_kill=1,
        time_ms=0.5,
        norm_level="N3",
        noise_level="Z0",
    )
    with runs_csv.open("a", newline="", encoding="utf-8") as handle:
        csv.writer(handle).writerow(dummy_e2.to_row())

    summary1, by_cut1, cex1, count1 = run_e1(PROJECT_ROOT / "configs" / "default.yaml", runs_csv, tables_dir)
    first_table = (tables_dir / "e1.csv").read_text(encoding="utf-8")
    first_by_cut = (tables_dir / "e1_snapshot_by_cut.csv").read_text(encoding="utf-8")
    first_cex = (tables_dir / "e1_counterexamples.csv").read_text(encoding="utf-8")
    with runs_csv.open("r", newline="", encoding="utf-8") as handle:
        rows_after_1 = list(csv.reader(handle))

    summary2, by_cut2, cex2, count2 = run_e1(PROJECT_ROOT / "configs" / "default.yaml", runs_csv, tables_dir)
    second_table = (tables_dir / "e1.csv").read_text(encoding="utf-8")
    second_by_cut = (tables_dir / "e1_snapshot_by_cut.csv").read_text(encoding="utf-8")
    second_cex = (tables_dir / "e1_counterexamples.csv").read_text(encoding="utf-8")
    with runs_csv.open("r", newline="", encoding="utf-8") as handle:
        rows_after_2 = list(csv.reader(handle))

    assert count1 == count2 == 814
    assert len(summary1) == len(summary2) == 12
    assert len(by_cut1) == len(by_cut2) == 7
    assert len(cex1) == len(cex2) == 8
    assert first_table == second_table
    assert first_by_cut == second_by_cut
    assert first_cex == second_cex
    assert len(rows_after_1) == len(rows_after_2) == 1 + 1 + 814
    assert all(len(r) == len(RUNS_CSV_COLUMNS) for r in rows_after_2)
    assert any(r[0] == "E2" and r[2] == "M01_1" for r in rows_after_2[1:])


def test_docs_have_no_personal_absolute_paths() -> None:
    """Verify markdown docs use relative paths without leaking personal machine directories."""
    for md_path in (
        PROJECT_ROOT / "README.md",
        PROJECT_ROOT / "docs" / "E1_Results_Summary.md",
    ):
        text = md_path.read_text(encoding="utf-8")
        assert "/Users/" not in text, f"Found hardcoded /Users/ path in {md_path}"


def test_continuous_reference_deterministic() -> None:
    """Verify run_continuous returns deterministic normalized Obs across runs."""
    inp = generate_inputs("B", 1, seed=20261207)[0]
    obs1, m1 = run_continuous("B", inp, clock_seed=12)
    obs2, m2 = run_continuous("B", inp, clock_seed=12)
    assert m1 == m2 == 4
    assert diff_normalized_obs(normalize_obs(obs1, "N3"), normalize_obs(obs2, "N3")) == []


def test_validate_cuts_against_config_and_mr2_structural_bytes() -> None:
    """Verify config cut validation detects drift and MR2 populates structural_bytes."""
    with (PROJECT_ROOT / "configs" / "default.yaml").open("r", encoding="utf-8") as handle:
        cfg = yaml.safe_load(handle)
    validate_cuts_against_config(cfg)

    bad_cfg = yaml.safe_load(yaml.safe_dump(cfg))
    bad_cfg["workflows"]["B"]["cut_classes"][2] = "wrong_class"
    with pytest.raises(ValueError, match="cut_classes mismatch"):
        validate_cuts_against_config(bad_cfg)

    inp_b = generate_inputs("B", 1, seed=20261207)[0]
    res_mr2 = check_mr2("B", inp_b, [1, 2, 3], clock_seed=10)
    assert res_mr2.killed == 0
    assert res_mr2.structural_bytes > 0
    assert res_mr2.bk_bytes < res_mr2.structural_bytes <= res_mr2.save_all_bytes


def test_stress_loop_5_rounds_zero_bugs(tmp_path: Path) -> None:
    """Run a 5-round rotating stress sweep verifying 0 bugs and valid CSV output."""
    out_csv = tmp_path / "stress_5.csv"
    rows, total_checks, total_bugs = run_stress_loop(
        rounds=5,
        base_seed=20261207,
        config_path=PROJECT_ROOT / "configs" / "default.yaml",
        out_csv=out_csv,
        verbose=False,
    )
    assert len(rows) == 5
    assert total_checks > 3000
    assert total_bugs == 0
    assert out_csv.exists()
