"""Unit tests for FakeClock, SubmissionStore, WorkflowA, and reference_workflow_a."""

from __future__ import annotations

import hashlib
from typing import Any

import pytest

from sut import (
    CONFIG_TO_FLAGS,
    FakeClock,
    SubmissionStore,
    WorkflowA,
    create_backend,
    create_session,
    reference_workflow_a,
)


def _sample_input_a(has_dependents: bool = True) -> dict[str, Any]:
    return {
        "user_id": "user_a_01",
        "device_id": "dev_primary",
        "alt_device_id": "dev_tablet",
        "other_user_id": "user_attacker",
        "other_device_id": "dev_attacker",
        "has_dependents": has_dependents,
        "steps": {
            1: {
                "full_name": "Nguyen Minh An",
                "email": "an.nguyen@example.edu",
                "national_id": "012345678901",
                "has_dependents": has_dependents,
            },
            2: {
                "dependents": [
                    {"name": "Nguyen Binh", "relation": "child", "age": 8},
                ]
            },
            3: {
                "attachment_name": "ho_so.pdf",
                "raw_content": "PDF-CONTENT-SAMPLE-001",
            },
            4: {"declared": True},
            5: {"submit": True},
        },
    }


def test_fake_clock_monotonic_and_skew() -> None:
    """FakeClock advances deterministically and rejects negative advance durations."""
    clock = FakeClock("2026-12-08T10:00:00Z")
    assert clock.now_iso() == "2026-12-08T10:00:00Z"
    clock.advance(5.0)
    assert clock.now_iso() == "2026-12-08T10:00:05Z"
    clock.apply_skew(-10.0)
    assert clock.now_iso() == "2026-12-08T09:59:55Z"
    with pytest.raises(ValueError, match="non-negative"):
        clock.advance(-1.0)


def test_submission_store_op_id_deduplication() -> None:
    """SubmissionStore persists once per op_id when deduplication is enabled."""
    store = SubmissionStore()
    first = store.submit(
        op_id="op_1",
        owner="u1",
        full_name="Tran Binh",
        email="binh@example.edu",
        national_id="999",
        has_dependents=False,
        dependents=[],
        attachment_name="a.pdf",
        file_hash="abc",
        declared=True,
        created_at="2026-12-08T00:00:00Z",
    )
    dup = store.submit(
        op_id="op_1",
        owner="u1",
        full_name="Tran Binh",
        email="binh@example.edu",
        national_id="999",
        has_dependents=False,
        dependents=[],
        attachment_name="a.pdf",
        file_hash="abc",
        declared=True,
        created_at="2026-12-08T00:01:00Z",
    )
    assert store.count() == 1
    assert dup["record_id"] == first["record_id"]
    assert store.latest()["record_id"] == first["record_id"]


@pytest.mark.parametrize("has_dependents", [True, False])
def test_workflow_a_full_run_matches_reference(has_dependents: bool) -> None:
    """WorkflowA matches the independent reference model across both branching paths."""
    inp = _sample_input_a(has_dependents=has_dependents)
    clock = FakeClock()
    store = create_backend("A", inp, clock)
    sess = create_session("A", store, clock, inp["user_id"], inp["device_id"], 0)

    expected_steps = [1, 2, 3, 4, 5] if has_dependents else [1, 3, 4, 5]
    executed: list[int] = []
    while True:
        nxt = sess.get_next_step()
        if nxt is None:
            break
        executed.append(nxt)
        sess.run_step(nxt, inp["steps"][nxt])

    assert executed == expected_steps
    obs = sess.observe()
    ref = reference_workflow_a(inp)

    assert obs["final_record"] == ref["final_record"]
    assert obs["current_step"] == ref["current_step"] == 5
    assert obs["submitted_count"] == ref["submitted_count"] == 1
    assert obs["unordered_tags"] == ref["unordered_tags"]
    expected_hash = hashlib.sha256(b"PDF-CONTENT-SAMPLE-001").hexdigest()
    assert obs["final_record"]["file_hash"] == expected_hash


def test_workflow_a_invalid_step_raises() -> None:
    """WorkflowA rejects unknown step indices."""
    inp = _sample_input_a(True)
    clock = FakeClock()
    sess = WorkflowA(SubmissionStore(), clock, inp["user_id"], inp["device_id"])
    with pytest.raises(ValueError, match="Invalid WorkflowA step index"):
        sess.run_step(99, {})


def test_workflow_a_save_restore_identity_and_isolation() -> None:
    """WorkflowA Save/Restore enforces JSON isolation, user ownership, cross-device resume, and op_id replay."""
    inp = _sample_input_a(True)
    clock = FakeClock()
    store = SubmissionStore()
    pre = WorkflowA(store, clock, inp["user_id"], inp["device_id"], session_seq=0)
    for step_idx in (1, 2, 3):
        pre.run_step(step_idx, inp["steps"][step_idx])

    snap = pre.save(3, CONFIG_TO_FLAGS["full"])
    assert set(snap.keys()) == {"I", "D", "P", "R"}

    # Mutating snapshot copy must not mutate pre-session fields.
    snap_copy = pre.json_roundtrip(snap)
    snap_copy["D"]["full_name"] = "TAMPERED"
    assert pre.full_name == "Nguyen Minh An"

    # Different user must be rejected.
    attacker = WorkflowA(store, clock, inp["other_user_id"], inp["other_device_id"], session_seq=1)
    assert attacker.restore(snap, inp["other_user_id"], inp["other_device_id"]) is False
    assert attacker.current_step == 0

    # Same user on another device succeeds and completes remaining steps.
    resumed = WorkflowA(store, clock, inp["user_id"], inp["alt_device_id"], session_seq=2)
    assert resumed.restore(snap, inp["user_id"], inp["alt_device_id"]) is True
    assert resumed.get_next_step() == 4
    resumed.run_step(4, inp["steps"][4])
    resumed.run_step(5, inp["steps"][5])
    assert resumed.get_next_step() is None

    # Replaying effect with same op_id does not duplicate submission.
    resumed.replay_effect()
    assert store.count() == 1
    assert resumed.observe()["final_record"] == reference_workflow_a(inp)["final_record"]
