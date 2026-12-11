"""Unit tests for SQLiteLedger, WorkflowB, and reference_workflow_b."""

from __future__ import annotations

from typing import Any

import pytest

from sut import (
    CONFIG_TO_FLAGS,
    FakeClock,
    SQLiteLedger,
    WorkflowB,
    create_backend,
    create_session,
    reference_workflow_b,
)


def _sample_input_b() -> dict[str, Any]:
    return {
        "user_id": "user_b_01",
        "device_id": "dev_primary",
        "alt_device_id": "dev_tablet",
        "other_user_id": "user_attacker",
        "other_device_id": "dev_attacker",
        "seed_state": {
            "customers": [{"customer_id": "cust_1", "balance": 5000.0}],
            "inventory": [
                {"warehouse_id": "wh_1", "item_id": "item_1", "stock": 40, "unit_price": 120.0},
                {"warehouse_id": "wh_1", "item_id": "item_2", "stock": 25, "unit_price": 50.0},
            ],
        },
        "steps": {
            1: {"customer_id": "cust_1", "warehouse_id": "wh_1"},
            2: {
                "items": [
                    {"item_id": "item_1", "qty": 2, "unit_price": 120.0},
                    {"item_id": "item_2", "qty": 3, "unit_price": 50.0},
                ]
            },
            3: {"confirm_payment": True},
            4: {"confirmed": True},
        },
    }


def test_sqlite_ledger_atomic_commit_dedupe_and_confirm() -> None:
    """SQLiteLedger deducts balance/stock once per op_id and marks orders confirmed."""
    ledger = SQLiteLedger()
    try:
        ledger.seed_customer("c1", balance=1000.0)
        ledger.seed_item("w1", "i1", stock=20, unit_price=25.0)
        items = [{"item_id": "i1", "qty": 4, "unit_price": 25.0}]

        res1 = ledger.commit_payment(
            op_id="op_100",
            owner="u1",
            customer_id="c1",
            warehouse_id="w1",
            items=items,
            total_amount=100.0,
            created_at="2026-12-10T00:00:00Z",
        )
        res2 = ledger.commit_payment(
            op_id="op_100",
            owner="u1",
            customer_id="c1",
            warehouse_id="w1",
            items=items,
            total_amount=100.0,
            created_at="2026-12-10T00:01:00Z",
        )
        assert res1["deduplicated"] is False
        assert res2["deduplicated"] is True
        assert res2["order_id"] == res1["order_id"]

        conf = ledger.confirm_order("op_100", customer_id="c1", warehouse_id="w1")
        assert conf is not None and conf["confirmed"] is True

        snap = ledger.get_snapshot("c1", "w1")
        assert snap["ledger_count"] == 1
        assert snap["customer"]["balance"] == 900.0
        assert snap["inventory_stock"]["i1"] == 16
        assert snap["latest_order"]["confirmed"] is True
    finally:
        ledger.close()


def test_workflow_b_full_run_matches_reference() -> None:
    """WorkflowB matches the independent TPC-C reference model end-to-end."""
    inp = _sample_input_b()
    clock = FakeClock()
    ledger = create_backend("B", inp, clock)
    try:
        sess = create_session("B", ledger, clock, inp["user_id"], inp["device_id"], 0)
        executed: list[int] = []
        while True:
            nxt = sess.get_next_step()
            if nxt is None:
                break
            executed.append(nxt)
            sess.run_step(nxt, inp["steps"][nxt])

        assert executed == [1, 2, 3, 4]
        obs = sess.observe()
        ref = reference_workflow_b(inp)

        assert obs["final_order"] == ref["final_order"]
        assert obs["current_step"] == ref["current_step"] == 4
        assert obs["ledger_count"] == ref["ledger_count"] == 1
        assert obs["customer_balance"] == ref["customer_balance"] == 4610.0
        assert obs["inventory_stock"] == ref["inventory_stock"] == {"item_1": 38, "item_2": 22}
        assert obs["unordered_tags"] == ref["unordered_tags"]
    finally:
        ledger.close()


def test_workflow_b_invalid_step_raises() -> None:
    """WorkflowB rejects unknown step indices."""
    inp = _sample_input_b()
    clock = FakeClock()
    ledger = SQLiteLedger()
    try:
        sess = WorkflowB(ledger, clock, inp["user_id"], inp["device_id"])
        with pytest.raises(ValueError, match="Invalid WorkflowB step index"):
            sess.run_step(5, {})
    finally:
        ledger.close()


def test_workflow_b_save_restore_identity_and_isolation() -> None:
    """WorkflowB Save/Restore enforces JSON isolation, ownership, cross-device resume, and replay idempotence."""
    inp = _sample_input_b()
    clock = FakeClock()
    ledger = create_backend("B", inp, clock)
    try:
        pre = WorkflowB(ledger, clock, inp["user_id"], inp["device_id"], session_seq=0)
        pre.run_step(1, inp["steps"][1])
        pre.run_step(2, inp["steps"][2])

        snap = pre.save(2, CONFIG_TO_FLAGS["full"])
        assert set(snap.keys()) == {"I", "D", "P", "R"}

        snap_copy = pre.json_roundtrip(snap)
        snap_copy["D"]["customer_id"] = "TAMPERED"
        assert pre.customer_id == "cust_1"

        attacker = WorkflowB(ledger, clock, inp["other_user_id"], inp["other_device_id"], session_seq=1)
        assert attacker.restore(snap, inp["other_user_id"], inp["other_device_id"]) is False
        assert attacker.current_step == 0

        resumed = WorkflowB(ledger, clock, inp["user_id"], inp["alt_device_id"], session_seq=2)
        assert resumed.restore(snap, inp["user_id"], inp["alt_device_id"]) is True
        assert resumed.get_next_step() == 3
        resumed.run_step(3, inp["steps"][3])
        resumed.run_step(4, inp["steps"][4])
        assert resumed.get_next_step() is None

        # Replay payment after confirm must not create a second ledger entry or double-charge.
        resumed.replay_effect()
        obs = resumed.observe()
        ref = reference_workflow_b(inp)
        assert obs["ledger_count"] == 1
        assert obs["customer_balance"] == ref["customer_balance"] == 4610.0
        assert obs["inventory_stock"] == ref["inventory_stock"]
        assert obs["final_order"] == ref["final_order"]
    finally:
        ledger.close()
