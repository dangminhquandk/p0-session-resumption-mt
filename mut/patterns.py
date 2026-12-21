"""Pattern-inspired mutants (P01-P06) implemented via non-invasive subclasses.

Note: These six mutants are *pattern-inspired* (archetypes derived from published
literature rather than direct replays of production bug commits). Internal
``fault_class="pattern_based"`` is retained for CSV/test compatibility.
"""

from __future__ import annotations

import hashlib
from typing import Any

from mut.operators import _make_session_wrapper_factories
from mut.registry import MutantSpec
from sut.base import BoundaryFlags
from sut.workflow_a import WorkflowA
from sut.workflow_b import WorkflowB


class _P01WorkflowA(WorkflowA):
    """P01: Android view-only state lost on activity recreation."""

    def save(self, cut_k: int, flags: BoundaryFlags = (True, True, True, True)) -> dict[str, Any]:
        snap = super().save(cut_k, flags)
        if "D" in snap:
            snap["D"]["declared"] = False
            snap["D"]["dependents"] = []
        return snap


class _P02WorkflowA(WorkflowA):
    """P02: Duplicate effect when restarting/replaying right after commit."""

    def save(self, cut_k: int, flags: BoundaryFlags = (True, True, True, True)) -> dict[str, Any]:
        snap = super().save(cut_k, flags)
        if cut_k == 5 and "R" in snap:
            snap["R"]["effect_committed"] = False
            snap["R"]["op_id"] = f"{self.op_id}_post_restart"
        return snap


class _P03WorkflowB(WorkflowB):
    """P03: Schema mismatch on restore coerces missing 'qty' to 0 instead of failing."""

    @staticmethod
    def _normalize_items(raw_items: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return [
            {
                "item_id": str(it["item_id"]),
                "qty": int(it.get("qty", 0)),
                "unit_price": float(it["unit_price"]),
            }
            for it in raw_items
        ]

    def save(self, cut_k: int, flags: BoundaryFlags = (True, True, True, True)) -> dict[str, Any]:
        snap = super().save(cut_k, flags)
        if "D" in snap and snap["D"].get("items"):
            migrated: list[dict[str, Any]] = []
            for it in snap["D"]["items"]:
                item_copy = dict(it)
                item_copy["quantity_str"] = str(item_copy.pop("qty", 0))
                migrated.append(item_copy)
            snap["D"]["items"] = migrated
        return snap


class _P04WorkflowA(WorkflowA):
    """P04: Attachment lost on screen rotation / view recreation."""

    def restore(self, snapshot: dict[str, Any], user_id: str, device_id: str) -> bool:
        ok = super().restore(snapshot, user_id, device_id)
        if ok and 3 in self.completed_steps:
            self.file_hash = hashlib.sha256(b"").hexdigest()
        return ok


class _P05WorkflowB(WorkflowB):
    """P05: Retry after timeout causes duplicate payment via unkeyed retry op_id."""

    def replay_effect(self, op_id: str | None = None) -> dict[str, Any]:
        if op_id is None and self.session_seq > 0:
            return super().replay_effect(op_id=f"{self.op_id}_timeout_retry")
        return super().replay_effect(op_id=op_id)


class _P06WorkflowB(WorkflowB):
    """P06: Repeated resume spawns parallel zombie session committing duplicate payment."""

    def run_step(self, step_idx: int, payload: dict[str, Any], op_id: str | None = None) -> dict[str, Any]:
        result = super().run_step(step_idx, payload, op_id=op_id)
        if step_idx == 3 and self.session_seq >= 2:
            effective_op_id = op_id if op_id is not None else self.op_id
            self._commit_payment(f"{effective_op_id}_parallel_sess")
        return result


def build_pattern_mutants() -> list[MutantSpec]:
    """Return the 6 pattern-inspired mutants P01-P06 (literature-grounded archetypes)."""
    return [
        MutantSpec(
            mutant_id="P01",
            operator_id="P01",
            workflow="A",
            fault_class="pattern_based",
            expected_mrs=("MR1",),
            description="View-only state (declared/dependents) lost on view recreation.",
            make_factories=lambda: _make_session_wrapper_factories("A", _P01WorkflowA),
        ),
        MutantSpec(
            mutant_id="P02",
            operator_id="P02",
            workflow="A",
            fault_class="pattern_based",
            expected_mrs=("MR4",),
            description="Post-commit restart clears receipt and rotates op_id, duplicating submission on replay.",
            make_factories=lambda: _make_session_wrapper_factories("A", _P02WorkflowA),
        ),
        MutantSpec(
            mutant_id="P03",
            operator_id="P03",
            workflow="B",
            fault_class="pattern_based",
            expected_mrs=("MR1",),
            description="Schema mismatch between quantity_str and qty silently zeroes line quantities on restore.",
            make_factories=lambda: _make_session_wrapper_factories("B", _P03WorkflowB),
        ),
        MutantSpec(
            mutant_id="P04",
            operator_id="P04",
            workflow="A",
            fault_class="pattern_based",
            expected_mrs=("MR1",),
            description="Attachment file_hash resets to empty-file hash upon view recreation on restore.",
            make_factories=lambda: _make_session_wrapper_factories("A", _P04WorkflowA),
        ),
        MutantSpec(
            mutant_id="P05",
            operator_id="P05",
            workflow="B",
            fault_class="pattern_based",
            expected_mrs=("MR4",),
            description="Timeout retry after restore generates new op_id, causing duplicate payment.",
            make_factories=lambda: _make_session_wrapper_factories("B", _P05WorkflowB),
        ),
        MutantSpec(
            mutant_id="P06",
            operator_id="P06",
            workflow="B",
            fault_class="pattern_based",
            expected_mrs=("MR2",),
            description="Repeated resume creates two parallel sessions that both commit payment at step 3.",
            make_factories=lambda: _make_session_wrapper_factories("B", _P06WorkflowB),
        ),
    ]
