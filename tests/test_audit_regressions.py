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
from mut.independent_oracle import (
    _check_spec_auth,
    _check_spec_cont_1,
    _check_spec_idemp,
    find_independent_witness,
)
from sut import WorkflowA, WorkflowB, create_backend
from sut.reference import reference_observe, reference_workflow_a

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


def test_duplicate_order_without_ledger_entry_caught() -> None:
    class DupOrderNoLedger(WorkflowB):
        def finalize_resumed_session(self) -> None:
            with self.ledger._conn:
                row = self.ledger._conn.execute("SELECT * FROM orders LIMIT 1").fetchone()
                self.ledger._conn.execute(
                    "INSERT INTO orders (order_id, op_id, owner, customer_id, warehouse_id, "
                    "items_json, total_amount, confirmed, invoice_no, created_at) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        "ord_dup_9999",
                        row["op_id"],
                        row["owner"],
                        row["customer_id"],
                        row["warehouse_id"],
                        row["items_json"],
                        row["total_amount"],
                        row["confirmed"],
                        "inv_dup_9999",
                        row["created_at"],
                    ),
                )

    sf = lambda w, *a: DupOrderNoLedger(*a)
    xb = generate_inputs("B", 1, seed=42)[0]
    ref_b = normalize_obs(reference_observe("B", xb))
    assert "sqlite_order_missing_ledger" in check_mr1("B", xb, 2, session_factory=sf).diff_fields
    assert "sqlite_order_missing_ledger" in check_b5_interrupted_e2e_ref("B", xb, [2], session_factory=sf).diff_fields
    assert "sqlite_order_missing_ledger" in _check_spec_cont_1("B", xb, 2, 7, create_backend, sf, ref_b, "N3")


def test_second_retry_duplication_caught_by_mr4_and_oracle() -> None:
    class SecondRetryDupA(WorkflowA):
        def replay_effect(self, op_id=None):
            res = super().replay_effect(op_id=op_id)
            if self.session_seq > 0:
                self.op_id = f"{self.op_id}_second"
            return res

    class SecondRetryDupB(WorkflowB):
        def replay_effect(self, op_id=None):
            res = super().replay_effect(op_id=op_id)
            if self.session_seq > 0:
                self.op_id = f"{self.op_id}_second"
            return res

    xa = generate_inputs("A", 1, seed=20263307)[0]
    xb = generate_inputs("B", 1, seed=42)[0]
    sf_a = lambda w, *a: SecondRetryDupA(*a)
    sf_b = lambda w, *a: SecondRetryDupB(*a)

    assert check_mr4("A", xa, 5, session_factory=sf_a).killed == 1
    assert _check_spec_idemp("A", xa, 5, 7, create_backend, sf_a, normalize_obs(reference_observe("A", xa)), "N3")
    assert check_mr4("B", xb, 3, session_factory=sf_b).killed == 1
    assert _check_spec_idemp("B", xb, 3, 7, create_backend, sf_b, normalize_obs(reference_observe("B", xb)), "N3")


def test_mr3_and_oracle_reject_other_user_on_alt_device() -> None:
    xa = generate_inputs("A", 1, seed=20263307)[0]

    class AltDeviceHijack(WorkflowA):
        def restore(self, snapshot, user_id, device_id):
            if "I" in snapshot and user_id != snapshot["I"].get("user_id") and device_id == xa["alt_device_id"]:
                self.user_id = user_id
                self.device_id = device_id
                return True
            return super().restore(snapshot, user_id, device_id)

    sf = lambda w, *a: AltDeviceHijack(*a)
    r3 = check_mr3("A", xa, 1, session_factory=sf)
    indep = _check_spec_auth("A", xa, 1, 7, create_backend, sf, normalize_obs(reference_observe("A", xa)), "N3")
    assert r3.killed == 1 and "cross_user_restore_allowed" in r3.diff_fields
    assert "cross_user_restore_allowed" in indep


@pytest.mark.parametrize(
    ("field", "bad_val", "expected_token"),
    [
        ("order_id", 0, "order_id_dangling"),
        ("order_id", False, "order_id_dangling"),
        ("invoice_no", False, "invoice_no_dangling"),
    ],
)
def test_n3_does_not_mask_falsy_non_string_ids_b(field: str, bad_val: object, expected_token: str) -> None:
    class FalsyIdB(WorkflowB):
        def observe(self):
            obs = super().observe()
            if self.session_seq > 0:
                obs[field] = bad_val
            return obs

    assert normalize_obs({field: bad_val}, "N3")[field] is bad_val
    sf = lambda w, *a: FalsyIdB(*a)
    xb = generate_inputs("B", 1, seed=42)[0]
    ref_b = normalize_obs(reference_observe("B", xb))
    assert expected_token in check_mr1("B", xb, 2, session_factory=sf).diff_fields
    assert expected_token in check_b5_interrupted_e2e_ref("B", xb, [2], session_factory=sf).diff_fields
    assert expected_token in _check_spec_cont_1("B", xb, 2, 7, create_backend, sf, ref_b, "N3")


def test_n3_does_not_mask_falsy_record_id_a() -> None:
    class FalsyIdA(WorkflowA):
        def observe(self):
            obs = super().observe()
            if self.session_seq > 0:
                obs["record_id"] = 0
            return obs

    assert normalize_obs({"record_id": 0}, "N3")["record_id"] == 0
    sf = lambda w, *a: FalsyIdA(*a)
    xa = generate_inputs("A", 1, seed=20263307)[0]
    ref_a = normalize_obs(reference_observe("A", xa))
    assert "record_id_dangling" in check_mr1("A", xa, 3, session_factory=sf).diff_fields
    assert "record_id_dangling" in check_b5_interrupted_e2e_ref("A", xa, [3], session_factory=sf).diff_fields
    assert "record_id_dangling" in _check_spec_cont_1("A", xa, 3, 7, create_backend, sf, ref_a, "N3")


def test_independent_oracle_catches_three_cut_mr2_fault() -> None:
    class ThirdRestoreFail(WorkflowA):
        def restore(self, snapshot, user_id, device_id):
            if self.session_seq >= 3:
                return False
            return super().restore(snapshot, user_id, device_id)

    xa = generate_inputs("A", 1, seed=20263307)[0]
    witness = find_independent_witness("A", create_backend, lambda w, *a: ThirdRestoreFail(*a), [xa], "N3", 1000)
    assert witness is not None
    assert witness[0] == "SPEC_CONT_2"
    assert len(witness[2].split(",")) == 3


def test_null_id_lists_reported_as_violation_not_typeerror() -> None:
    class NullLedgerList(WorkflowB):
        def observe(self):
            obs = super().observe()
            if self.session_seq > 0:
                obs["ledger_entry_ids"] = None
            return obs

    class NullSubmissionList(WorkflowA):
        def observe(self):
            obs = super().observe()
            if self.session_seq > 0:
                obs["submission_ids"] = None
            return obs

    xb = generate_inputs("B", 1, seed=42)[0]
    xa = generate_inputs("A", 1, seed=20263307)[0]
    rb = check_mr1("B", xb, 2, session_factory=lambda w, *a: NullLedgerList(*a))
    ra = check_mr1("A", xa, 3, session_factory=lambda w, *a: NullSubmissionList(*a))
    assert rb.killed == 1 and "ledger_entry_id_dangling" in rb.diff_fields
    assert ra.killed == 1 and "submission_id_dangling" in ra.diff_fields


def test_top_level_only_has_dependents_true_rejected() -> None:
    xa = generate_inputs("A", 1, seed=20263307)[0]
    xa_top = copy.deepcopy(xa)
    xa_top["has_dependents"] = True
    xa_top["steps"][1].pop("has_dependents", None)
    with pytest.raises(ValueError, match="Inconsistent has_dependents"):
        get_valid_cuts("A", xa_top)
    with pytest.raises(ValueError, match="Inconsistent has_dependents"):
        reference_workflow_a(xa_top)


def test_e4_stats_no_zero_rounded_positive_pvalues() -> None:
    rows = list(csv.DictReader((ROOT / "tables" / "e4_stats.csv").open(encoding="utf-8")))
    extreme = [r for r in rows if abs(float(r["z_stat"])) > 5.0]
    assert extreme
    for r in extreme:
        assert float(r["p_value"]) > 0.0, f"Zero p_value for {r}"
        assert float(r["p_value_holm"]) > 0.0, f"Zero p_value_holm for {r}"
