"""Regression tests for Wave A review fixes and Audit 2026-12-22 findings."""

from __future__ import annotations

import copy
import csv
from dataclasses import replace
from pathlib import Path

import pytest

from base.baselines import check_b5_interrupted_e2e_ref
from gen.cuts import get_valid_cuts, steps_for_input
from gen.inputs import generate_inputs
from mr.normalize import diff_normalized_obs, normalize_obs
from mr.relations import check_idempotence, check_mr1, check_mr2, check_mr3, check_mr4
from mut.filter import get_all_mutants, screen_all_mutants
from mut.independent_oracle import _check_spec_auth, _check_spec_cont_1, _check_spec_idemp
from sut import WorkflowA, WorkflowB, create_backend
from sut.reference import reference_observe

ROOT = Path(__file__).resolve().parent.parent


@pytest.mark.parametrize(
    ("sql", "expected_token"),
    [
        ("UPDATE ledger_entries SET amount = 0", "sqlite_ledger_amount_mismatch"),
        ("UPDATE ledger_entries SET order_id = 'ghost'", "sqlite_ledger_order_fk"),
        ("UPDATE orders SET op_id = 'ghost'", "sqlite_op_id_mismatch"),
    ],
)
def test_sqlite_ledger_invariants_caught_by_mr_and_oracle(sql: str, expected_token: str) -> None:
    class BadSQLite(WorkflowB):
        def finalize_resumed_session(self) -> None:
            with self.ledger._conn:
                self.ledger._conn.execute(sql)

    sf = lambda w, *a: BadSQLite(*a)
    xb = generate_inputs("B", 1, seed=20263407)[0]
    ref_norm = normalize_obs(reference_observe("B", xb))

    for res in (
        check_mr1("B", xb, 2, session_factory=sf),
        check_mr4("B", xb, 2, session_factory=sf),
        check_b5_interrupted_e2e_ref("B", xb, [2], session_factory=sf),
    ):
        assert res.killed == 1
        assert expected_token in res.diff_fields

    indep = _check_spec_cont_1("B", xb, 2, 7, create_backend, sf, ref_norm, "N3")
    assert expected_token in indep


@pytest.mark.parametrize("bad_id", ["nonexistent-order", "ghost"])
def test_n3_does_not_mask_dangling_order_id(bad_id: str) -> None:
    class GhostOrderObs(WorkflowB):
        def observe(self):
            obs = super().observe()
            if self.session_seq > 0:
                obs["order_id"] = bad_id
            return obs

    sf = lambda w, *a: GhostOrderObs(*a)
    xb = generate_inputs("B", 1, seed=20263407)[0]
    ref_norm = normalize_obs(reference_observe("B", xb))

    r1 = check_mr1("B", xb, 2, session_factory=sf)
    b5 = check_b5_interrupted_e2e_ref("B", xb, [2], session_factory=sf)
    indep = _check_spec_cont_1("B", xb, 2, 7, create_backend, sf, ref_norm, "N3")
    assert r1.killed == 1 and "order_id_dangling" in r1.diff_fields
    assert b5.killed == 1 and "order_id_dangling" in b5.diff_fields
    assert "order_id_dangling" in indep


def test_n3_does_not_mask_dangling_record_id() -> None:
    class GhostRecObs(WorkflowA):
        def observe(self):
            obs = super().observe()
            if self.session_seq > 0:
                obs["record_id"] = "nonexistent-rec"
            return obs

    sf = lambda w, *a: GhostRecObs(*a)
    xa = generate_inputs("A", 1, seed=20263307)[0]
    ref_norm = normalize_obs(reference_observe("A", xa))

    r1 = check_mr1("A", xa, 3, session_factory=sf)
    b5 = check_b5_interrupted_e2e_ref("A", xa, [3], session_factory=sf)
    indep = _check_spec_cont_1("A", xa, 3, 7, create_backend, sf, ref_norm, "N3")
    assert r1.killed == 1 and "record_id_dangling" in r1.diff_fields
    assert b5.killed == 1 and "record_id_dangling" in b5.diff_fields
    assert "record_id_dangling" in indep


def test_mr3_and_oracle_reject_other_user_on_same_device() -> None:
    class SameDeviceHijack(WorkflowA):
        def restore(self, snapshot, user_id, device_id):
            if "I" in snapshot and snapshot["I"].get("device_id") == device_id:
                self.user_id = user_id
                self.device_id = device_id
                return True
            return super().restore(snapshot, user_id, device_id)

    sf = lambda w, *a: SameDeviceHijack(*a)
    xa = generate_inputs("A", 1, seed=20263307)[0]
    ref_norm = normalize_obs(reference_observe("A", xa))

    r3 = check_mr3("A", xa, 1, session_factory=sf)
    indep = _check_spec_auth("A", xa, 1, 7, create_backend, sf, ref_norm, "N3")
    assert r3.killed == 1 and "cross_user_restore_allowed" in r3.diff_fields
    assert "cross_user_restore_allowed" in indep


def test_non_terminal_get_next_step_caught_by_mr_and_oracle() -> None:
    class NonTerminal(WorkflowA):
        def get_next_step(self):
            if self.session_seq > 0 and self.current_step == 5:
                return 5
            return super().get_next_step()

    sf = lambda w, *a: NonTerminal(*a)
    xa = generate_inputs("A", 1, seed=20263307)[0]
    ref_norm = normalize_obs(reference_observe("A", xa))

    for res in (
        check_mr1("A", xa, 3, session_factory=sf),
        check_mr2("A", xa, [1, 3], session_factory=sf),
        check_b5_interrupted_e2e_ref("A", xa, [3], session_factory=sf),
    ):
        assert res.killed == 1 and "workflow_not_terminated" in res.diff_fields

    indep = _check_spec_cont_1("A", xa, 3, 7, create_backend, sf, ref_norm, "N3")
    assert "workflow_not_terminated" in indep


def test_json_strict_bool_vs_int_diff() -> None:
    assert diff_normalized_obs({"confirmed": True}, {"confirmed": 1}) == ["confirmed"]
    assert diff_normalized_obs({"confirmed": False}, {"confirmed": 0}) == ["confirmed"]
    assert diff_normalized_obs({"nested": {"flag": True}}, {"nested": {"flag": 1}}) == ["nested"]
    assert diff_normalized_obs({"arr": [True]}, {"arr": [1]}) == ["arr"]
    assert diff_normalized_obs({"amount": 100}, {"amount": 100.0}) == []


def test_workflow_a_has_dependents_consistency() -> None:
    xa = generate_inputs("A", 1, seed=20263307)[0]
    xa_no_top = copy.deepcopy(xa)
    xa_no_top.pop("has_dependents", None)
    xa_no_top["steps"][1]["has_dependents"] = False
    assert [c.cut_k for c in get_valid_cuts("A", xa_no_top)] == [1, 3, 4, 5]
    assert steps_for_input("A", xa_no_top) == [1, 3, 4, 5]
    assert check_mr1("A", xa_no_top, 1).killed == 0

    xa_conflict = copy.deepcopy(xa)
    xa_conflict["has_dependents"] = True
    xa_conflict["steps"][1]["has_dependents"] = False
    with pytest.raises(ValueError, match="Inconsistent has_dependents"):
        get_valid_cuts("A", xa_conflict)


def test_wave_a_regressions() -> None:
    # 1. Fallback inventory preserved in reference oracle and B5
    x_inv = {
        "user_id": "u",
        "device_id": "d",
        "initial_balance": 1000,
        "steps": {
            1: {"customer_id": "c", "warehouse_id": "w"},
            2: {"items": [{"item_id": "i", "qty": 2, "unit_price": 10, "initial_stock": 200}]},
            3: {},
            4: {},
        },
    }
    assert reference_observe("B", x_inv)["inventory_stock"] == {"i": 198}
    assert check_b5_interrupted_e2e_ref("B", x_inv, [2]).killed == 0

    # 2. Rejected MR3 restore mutating balance
    class BadMR3Bal(WorkflowB):
        def restore(self, snapshot, user_id, device_id):
            if user_id != snapshot["I"]["user_id"]:
                self.ledger.seed_customer(snapshot["D"]["customer_id"], balance=0)
                return False
            return super().restore(snapshot, user_id, device_id)

    sf_b = lambda w, *a: BadMR3Bal(*a)
    xb = generate_inputs("B", 1, seed=20263407)[0]
    assert check_mr3("B", xb, 2, session_factory=sf_b).killed == 1
    assert _check_spec_auth("B", xb, 2, 7, create_backend, sf_b, normalize_obs(reference_observe("B", xb)), "N3")

    # 3. Retry must not repair skipped first commit
    class SkipCommit(WorkflowA):
        def run_step(self, step_idx, payload, op_id=None):
            if step_idx == 5 and self.session_seq > 0:
                self.completed_steps.append(5)
                self.current_step = 5
                return {}
            return super().run_step(step_idx, payload, op_id)

    sf_a = lambda w, *a: SkipCommit(*a)
    xa = generate_inputs("A", 1, seed=20263307)[0]
    assert check_mr4("A", xa, 4, session_factory=sf_a).killed == 1
    assert _check_spec_idemp("A", xa, 4, 7, create_backend, sf_a, normalize_obs(reference_observe("A", xa)), "N3")

    # 4. Second restore corrupting op_id caught by idempotence check
    class BadIdempR2(WorkflowA):
        def restore(self, *args):
            ok = super().restore(*args)
            if self.session_seq == 2:
                self.op_id = "lost"
            return ok

    res_idemp = check_idempotence("A", xa, 1, session_factory=lambda w, *a: BadIdempR2(*a))
    assert res_idemp.killed == 1 and "idempotence_R" in res_idemp.diff_fields

    # 5. Unknown survivor not silently removed
    original = next(m for m in get_all_mutants() if m.mutant_id == "M02_A_eq")
    candidate = replace(original, mutant_id="UNCONFIRMED")
    with pytest.raises(ValueError, match="No independent witness"):
        screen_all_mutants([candidate], n_inputs=1, base_seed=20261207)


def test_stats_precision_and_e3_rtk_consistency() -> None:
    e2_stats = list(csv.DictReader((ROOT / "tables" / "e2_stats.csv").open(encoding="utf-8")))
    mr_b1 = next(r for r in e2_stats if r["comparison"] == "MR vs B1" and r["metric"] == "kill_rate")
    p_val = float(mr_b1["p_value"])
    assert 0.0 < p_val < 1e-9

    e3_c30 = {r["strategy"]: r for r in csv.DictReader((ROOT / "tables" / "e3_controlled_30seeds.csv").open(encoding="utf-8"))}
    e3_cost = {r["strategy"]: r for r in csv.DictReader((ROOT / "tables" / "e3_cost_comparison.csv").open(encoding="utf-8"))}
    assert e3_c30["S2_ctrl"]["mean_mutant_rtk"] == e3_cost["S2_ctrl"]["mean_rtk_censored"] == "6.85"
    assert e3_c30["S1"]["mean_mutant_rtk"] == e3_cost["S1"]["mean_rtk_censored"] == "5.22"
