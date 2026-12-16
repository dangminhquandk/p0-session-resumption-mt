"""Generated mutation operators M01-M21 implemented strictly via subclasses/wrappers."""

from __future__ import annotations

import copy
from typing import Any

import sut as sut_pkg
from mr.relations import BackendFactory, SessionFactory
from mut.registry import MutantSpec
from sut.base import BoundaryFlags
from sut.clock import FakeClock
from sut.sqlite_ledger import SQLiteLedger
from sut.workflow_a import SubmissionStore, WorkflowA
from sut.workflow_b import WorkflowB


def _make_session_wrapper_factories(
    target_wf: str,
    mutant_cls: type[WorkflowA] | type[WorkflowB],
) -> tuple[BackendFactory, SessionFactory]:
    """Build (backend_factory, session_factory) instantiating ``mutant_cls`` for ``target_wf``."""

    def backend_factory(workflow_id: str, input_data: dict[str, Any], clock: FakeClock) -> Any:
        return sut_pkg.create_backend(workflow_id, input_data, clock)

    def session_factory(
        workflow_id: str,
        backend: Any,
        clock: FakeClock,
        user_id: str,
        device_id: str,
        session_seq: int = 0,
    ) -> Any:
        if workflow_id == target_wf:
            if target_wf == "A":
                return mutant_cls(
                    store=backend,
                    clock=clock,
                    user_id=user_id,
                    device_id=device_id,
                    session_seq=session_seq,
                )
            return mutant_cls(
                ledger=backend,
                clock=clock,
                user_id=user_id,
                device_id=device_id,
                session_seq=session_seq,
            )
        return sut_pkg.create_session(workflow_id, backend, clock, user_id, device_id, session_seq)

    return backend_factory, session_factory


# ---------------------------------------------------------------------------
# Class 1: Data loss (M01, M02, M03)
# ---------------------------------------------------------------------------


class _M01A1WorkflowA(WorkflowA):
    def save(self, cut_k: int, flags: BoundaryFlags = (True, True, True, True)) -> dict[str, Any]:
        snap = super().save(cut_k, flags)
        if "D" in snap:
            snap["D"]["email"] = ""
        return snap


class _M01A2WorkflowA(WorkflowA):
    def save(self, cut_k: int, flags: BoundaryFlags = (True, True, True, True)) -> dict[str, Any]:
        snap = super().save(cut_k, flags)
        if "D" in snap:
            snap["D"]["dependents"] = []
        return snap


class _M01A3WorkflowA(WorkflowA):
    def save(self, cut_k: int, flags: BoundaryFlags = (True, True, True, True)) -> dict[str, Any]:
        snap = super().save(cut_k, flags)
        if "D" in snap:
            snap["D"]["file_hash"] = ""
        return snap


class _M02AWorkflowA(WorkflowA):
    def save(self, cut_k: int, flags: BoundaryFlags = (True, True, True, True)) -> dict[str, Any]:
        snap = super().save(cut_k, flags)
        if "D" in snap:
            snap["D"]["attachment_name"] = str(snap["D"].get("attachment_name", ""))[:4]
            snap["D"]["file_hash"] = str(snap["D"].get("file_hash", ""))[:8]
        return snap


class _M02AEqWorkflowA(WorkflowA):
    """Equivalent candidate: drops raw upload buffer in save_all() only while preserving B_k."""

    def save_all(self) -> dict[str, Any]:
        payload = super().save_all()
        if "ui_buffers" in payload and "raw_attachment_buffer" in payload["ui_buffers"]:
            payload["ui_buffers"]["raw_attachment_buffer"] = ""
        return payload


class _M03BWorkflowB(WorkflowB):
    def save(self, cut_k: int, flags: BoundaryFlags = (True, True, True, True)) -> dict[str, Any]:
        snap = super().save(cut_k, flags)
        if "D" in snap:
            snap["D"]["items"] = []
            snap["D"]["total_amount"] = 0.0
        return snap


# ---------------------------------------------------------------------------
# Class 2: Identity (M04, M05, M06)
# ---------------------------------------------------------------------------


class _M04AWorkflowA(WorkflowA):
    def restore(self, snapshot: dict[str, Any], user_id: str, device_id: str) -> bool:
        orig_device = snapshot.get("I", {}).get("device_id") if "I" in snapshot else None
        ok = super().restore(snapshot, user_id, device_id)
        if ok and orig_device is not None and device_id != orig_device:
            self.user_id = f"wrong_{device_id}"
        return ok


class _M04BWorkflowB(WorkflowB):
    def restore(self, snapshot: dict[str, Any], user_id: str, device_id: str) -> bool:
        patched = copy.deepcopy(snapshot)
        if "I" in patched and isinstance(patched["I"], dict):
            patched["I"]["user_id"] = user_id
        return super().restore(patched, user_id, device_id)


class _M05AWorkflowA(WorkflowA):
    def restore(self, snapshot: dict[str, Any], user_id: str, device_id: str) -> bool:
        ok = super().restore(snapshot, user_id, device_id)
        if ok:
            self.op_id = f"{self.op_id}_regen_{self.session_seq}"
        return ok


class _M05BWorkflowB(WorkflowB):
    def restore(self, snapshot: dict[str, Any], user_id: str, device_id: str) -> bool:
        ok = super().restore(snapshot, user_id, device_id)
        if ok:
            self.op_id = f"{self.op_id}_regen_{self.session_seq}"
        return ok


class _M06AWorkflowA(WorkflowA):
    def restore(self, snapshot: dict[str, Any], user_id: str, device_id: str) -> bool:
        patched = copy.deepcopy(snapshot)
        if "I" in patched and isinstance(patched["I"], dict):
            patched["I"]["user_id"] = user_id
        return super().restore(patched, user_id, device_id)


class _M06BWorkflowB(WorkflowB):
    def restore(self, snapshot: dict[str, Any], user_id: str, device_id: str) -> bool:
        if "I" in snapshot and snapshot["I"].get("device_id") != device_id:
            return False
        return super().restore(snapshot, user_id, device_id)


# ---------------------------------------------------------------------------
# Class 3: Step offset / post-restore validation (M07, M08, M09, M10)
# ---------------------------------------------------------------------------


class _M07AWorkflowA(WorkflowA):
    def restore(self, snapshot: dict[str, Any], user_id: str, device_id: str) -> bool:
        ok = super().restore(snapshot, user_id, device_id)
        if ok and self.current_step >= 1:
            self.current_step -= 1
            self.completed_steps = [s for s in self.completed_steps if s <= self.current_step]
        return ok


class _M08AWorkflowA(WorkflowA):
    def restore(self, snapshot: dict[str, Any], user_id: str, device_id: str) -> bool:
        ok = super().restore(snapshot, user_id, device_id)
        if ok:
            self.current_step = min(5, self.current_step + 1)
        return ok


class _M09BWorkflowB(WorkflowB):
    def restore(self, snapshot: dict[str, Any], user_id: str, device_id: str) -> bool:
        ok = super().restore(snapshot, user_id, device_id)
        if ok and self.current_step >= 1:
            self.current_step = 1
            self.completed_steps = [1]
        return ok


class _M10AWorkflowA(WorkflowA):
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._resumed_unvalidated = False

    def restore(self, snapshot: dict[str, Any], user_id: str, device_id: str) -> bool:
        ok = super().restore(snapshot, user_id, device_id)
        if ok:
            self._resumed_unvalidated = True
        return ok

    def run_step(self, step_idx: int, payload: dict[str, Any], op_id: str | None = None) -> dict[str, Any]:
        if step_idx == 5 and self._resumed_unvalidated and "step_4" not in self._validation_cache:
            self.declared = False
        return super().run_step(step_idx, payload, op_id=op_id)


# ---------------------------------------------------------------------------
# Class 4: Multiplicity (M11, M12, M13)
# ---------------------------------------------------------------------------


class _M11AWorkflowA(WorkflowA):
    def restore(self, snapshot: dict[str, Any], user_id: str, device_id: str) -> bool:
        ok = super().restore(snapshot, user_id, device_id)
        if ok:
            self.effect_committed = False
        return ok

    def replay_effect(self, op_id: str | None = None) -> dict[str, Any]:
        if op_id is None and self.session_seq > 0 and not self.effect_committed:
            return super().replay_effect(op_id=f"{self.op_id}_retry")
        return super().replay_effect(op_id=op_id)


class _M11BWorkflowB(WorkflowB):
    def restore(self, snapshot: dict[str, Any], user_id: str, device_id: str) -> bool:
        ok = super().restore(snapshot, user_id, device_id)
        if ok:
            self.effect_committed = False
        return ok

    def replay_effect(self, op_id: str | None = None) -> dict[str, Any]:
        if op_id is None and self.session_seq > 0 and not self.effect_committed:
            return super().replay_effect(op_id=f"{self.op_id}_retry")
        return super().replay_effect(op_id=op_id)


class _NoDedupeSubmissionStore(SubmissionStore):
    def submit(self, *args: Any, **kwargs: Any) -> dict[str, Any]:
        kwargs["dedupe_enabled"] = False
        return super().submit(*args, **kwargs)


def _make_m12_a_factories() -> tuple[BackendFactory, SessionFactory]:
    def backend_factory(workflow_id: str, input_data: dict[str, Any], clock: FakeClock) -> Any:
        if workflow_id == "A":
            del input_data, clock
            return _NoDedupeSubmissionStore()
        return sut_pkg.create_backend(workflow_id, input_data, clock)

    return backend_factory, sut_pkg.create_session


class _NoDedupeSQLiteLedger(SQLiteLedger):
    def commit_payment(self, *args: Any, **kwargs: Any) -> dict[str, Any]:
        kwargs["dedupe_enabled"] = False
        return super().commit_payment(*args, **kwargs)


def _make_m12_b_factories() -> tuple[BackendFactory, SessionFactory]:
    def backend_factory(workflow_id: str, input_data: dict[str, Any], clock: FakeClock) -> Any:
        if workflow_id == "B":
            gold = sut_pkg.create_backend("B", input_data, clock)
            mutant_ledger = _NoDedupeSQLiteLedger()
            # Copy seeded customers & inventory from golden helper
            seed_src = input_data.get("seed_state", input_data)
            snap_seed = gold.get_snapshot(
                seed_src["customers"][0]["customer_id"],
                seed_src["inventory"][0]["warehouse_id"],
            )
            gold.close()
            for cust in seed_src.get("customers", []):
                mutant_ledger.seed_customer(
                    customer_id=str(cust["customer_id"]),
                    balance=float(cust.get("balance", 10000.0)),
                    name=str(cust.get("name", "")),
                    credit_limit=float(cust.get("credit_limit", 10000.0)),
                )
            for inv in seed_src.get("inventory", []):
                mutant_ledger.seed_item(
                    warehouse_id=str(inv["warehouse_id"]),
                    item_id=str(inv["item_id"]),
                    stock=int(inv.get("stock", 100)),
                    unit_price=float(inv.get("unit_price", 10.0)),
                    item_name=str(inv.get("item_name", "")),
                )
            del snap_seed
            return mutant_ledger
        return sut_pkg.create_backend(workflow_id, input_data, clock)

    return backend_factory, sut_pkg.create_session


class _M13BWorkflowB(WorkflowB):
    def save(self, cut_k: int, flags: BoundaryFlags = (True, True, True, True)) -> dict[str, Any]:
        snap = super().save(cut_k, flags)
        if self.session_seq >= 1 and "D" in snap and snap["D"].get("items"):
            dup_items = copy.deepcopy(snap["D"]["items"])
            snap["D"]["items"] = snap["D"]["items"] + dup_items
            snap["D"]["total_amount"] = round(float(snap["D"]["total_amount"]) * 2.0, 2)
        return snap


# ---------------------------------------------------------------------------
# Class 5: Dependency & connectivity (M14, M15, M16)
# ---------------------------------------------------------------------------


class _M14BWorkflowB(WorkflowB):
    def _commit_payment(self, effective_op_id: str) -> dict[str, Any]:
        items_to_commit = [] if self.session_seq >= 1 else self.items
        result = self.ledger.commit_payment(
            op_id=effective_op_id,
            owner=self.user_id,
            customer_id=self.customer_id,
            warehouse_id=self.warehouse_id,
            items=items_to_commit,
            total_amount=self.total_amount,
            created_at=self.clock.now_iso(),
            dedupe_enabled=True,
        )
        self.effect_committed = True
        return result


class _M15AWorkflowA(WorkflowA):
    def restore(self, snapshot: dict[str, Any], user_id: str, device_id: str) -> bool:
        keys = list(snapshot.keys())
        ok = super().restore(snapshot, user_id, device_id)
        if ok and "P" in snapshot and "D" in snapshot and keys.index("P") < keys.index("D"):
            # Out-of-order component deserialization bug: restoring progress (P) before data (D)
            # prematurely locks completed-step bindings and clears restored step-1/step-3 references.
            if 1 in self.completed_steps:
                self.email = ""
            if 3 in self.completed_steps:
                self.file_hash = ""
        return ok


class _M16BWorkflowB(WorkflowB):
    def save(self, cut_k: int, flags: BoundaryFlags = (True, True, True, True)) -> dict[str, Any]:
        snap = super().save(cut_k, flags)
        if cut_k == 2:
            self.ledger.commit_payment(
                op_id=f"orphan_{self.session_id}",
                owner=self.user_id,
                customer_id=self.customer_id,
                warehouse_id=self.warehouse_id,
                items=[],
                total_amount=0.0,
                created_at=self.clock.now_iso(),
                dedupe_enabled=True,
            )
        return snap


# ---------------------------------------------------------------------------
# Class 6: Control dependence (M17)
# ---------------------------------------------------------------------------


class _M17AWorkflowA(WorkflowA):
    def save(self, cut_k: int, flags: BoundaryFlags = (True, True, True, True)) -> dict[str, Any]:
        snap = super().save(cut_k, flags)
        if "P" in snap and isinstance(snap["P"], dict):
            snap["P"].pop("has_dependents", None)
        return snap


# ---------------------------------------------------------------------------
# Class 7: Schema, expiry & atomicity (M18, M19, M20, M21)
# ---------------------------------------------------------------------------


class _M18AWorkflowA(WorkflowA):
    def save(self, cut_k: int, flags: BoundaryFlags = (True, True, True, True)) -> dict[str, Any]:
        snap = super().save(cut_k, flags)
        if "D" in snap and isinstance(snap["D"], dict):
            d = snap["D"]
            d["applicant_name"] = d.pop("full_name", "")
            d["doc_hash"] = d.pop("file_hash", "")
        return snap


class _M18BEqWorkflowB(WorkflowB):
    """Equivalent candidate: attaches benign schema_version metadata ignored by restore."""

    def save(self, cut_k: int, flags: BoundaryFlags = (True, True, True, True)) -> dict[str, Any]:
        snap = super().save(cut_k, flags)
        snap["schema_version"] = 1
        return snap


class _M19BWorkflowB(WorkflowB):
    def save(self, cut_k: int, flags: BoundaryFlags = (True, True, True, True)) -> dict[str, Any]:
        snap = super().save(cut_k, flags)
        if "D" in snap and isinstance(snap["D"], dict):
            snap["D"]["items"] = []
        return snap


class _M20AWorkflowA(WorkflowA):
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._expired_accepted = False

    def save(self, cut_k: int, flags: BoundaryFlags = (True, True, True, True)) -> dict[str, Any]:
        snap = super().save(cut_k, flags)
        snap["expires_at_epoch"] = int(self.clock.now().timestamp()) + 30
        return snap

    def restore(self, snapshot: dict[str, Any], user_id: str, device_id: str) -> bool:
        ok = super().restore(snapshot, user_id, device_id)
        if ok and "expires_at_epoch" in snapshot:
            if int(self.clock.now().timestamp()) > int(snapshot["expires_at_epoch"]):
                self._expired_accepted = True
        return ok

    def _commit_submission(self, effective_op_id: str) -> dict[str, Any]:
        owner = "expired_session" if self._expired_accepted else self.user_id
        record = self.store.submit(
            op_id=effective_op_id,
            owner=owner,
            full_name=self.full_name,
            email=self.email,
            national_id=self.national_id,
            has_dependents=self.has_dependents,
            dependents=self.dependents,
            attachment_name=self.attachment_name,
            file_hash=self.file_hash,
            declared=self.declared,
            created_at=self.clock.now_iso(),
            dedupe_enabled=True,
        )
        self.effect_committed = True
        return record


class _M21AWorkflowA(WorkflowA):
    def save(self, cut_k: int, flags: BoundaryFlags = (True, True, True, True)) -> dict[str, Any]:
        snap = super().save(cut_k, flags)
        if "D" not in snap:
            return snap
        cached = getattr(self.store, "_first_draft_d", None)
        if cached is None:
            setattr(self.store, "_first_draft_d", copy.deepcopy(snap["D"]))
        else:
            snap["D"] = copy.deepcopy(cached)
        return snap


def build_generated_mutants() -> list[MutantSpec]:
    """Return all 30 generated mutants spanning operators M01-M21."""
    return [
        MutantSpec(
            mutant_id="M01_A1",
            operator_id="M01",
            workflow="A",
            fault_class="data_loss",
            expected_mrs=("MR1", "MR2"),
            description="Drop step-1 email field during Save.",
            make_factories=lambda: _make_session_wrapper_factories("A", _M01A1WorkflowA),
        ),
        MutantSpec(
            mutant_id="M01_A2",
            operator_id="M01",
            workflow="A",
            fault_class="data_loss",
            expected_mrs=("MR1", "MR2"),
            description="Drop step-2 household dependents list during Save.",
            make_factories=lambda: _make_session_wrapper_factories("A", _M01A2WorkflowA),
        ),
        MutantSpec(
            mutant_id="M01_A3",
            operator_id="M01",
            workflow="A",
            fault_class="data_loss",
            expected_mrs=("MR1", "MR2"),
            description="Drop step-3 attachment file_hash during Save.",
            make_factories=lambda: _make_session_wrapper_factories("A", _M01A3WorkflowA),
        ),
        MutantSpec(
            mutant_id="M02_A",
            operator_id="M02",
            workflow="A",
            fault_class="data_loss",
            expected_mrs=("MR1", "MR2"),
            description="Truncate attachment_name and file_hash metadata during Save.",
            make_factories=lambda: _make_session_wrapper_factories("A", _M02AWorkflowA),
        ),
        MutantSpec(
            mutant_id="M02_A_eq",
            operator_id="M02",
            workflow="A",
            fault_class="data_loss",
            expected_mrs=("MR1", "MR2"),
            description="Clear transient raw_attachment_buffer in save_all() only (equivalent candidate).",
            make_factories=lambda: _make_session_wrapper_factories("A", _M02AEqWorkflowA),
            is_equivalent_candidate=True,
        ),
        MutantSpec(
            mutant_id="M03_B",
            operator_id="M03",
            workflow="B",
            fault_class="data_loss",
            expected_mrs=("MR1", "MR2"),
            description="Drop step-2 order line items and total_amount during Save.",
            make_factories=lambda: _make_session_wrapper_factories("B", _M03BWorkflowB),
        ),
        MutantSpec(
            mutant_id="M04_A",
            operator_id="M04",
            workflow="A",
            fault_class="identity",
            expected_mrs=("MR3",),
            description="Cross-device restore binds session to wrong user_id.",
            make_factories=lambda: _make_session_wrapper_factories("A", _M04AWorkflowA),
        ),
        MutantSpec(
            mutant_id="M04_B",
            operator_id="M04",
            workflow="B",
            fault_class="identity",
            expected_mrs=("MR3",),
            description="Restore binds session to caller user_id without owner verification.",
            make_factories=lambda: _make_session_wrapper_factories("B", _M04BWorkflowB),
        ),
        MutantSpec(
            mutant_id="M05_A",
            operator_id="M05",
            workflow="A",
            fault_class="identity",
            expected_mrs=("MR4",),
            description="Regenerate fresh op_id on Restore in Workflow A.",
            make_factories=lambda: _make_session_wrapper_factories("A", _M05AWorkflowA),
        ),
        MutantSpec(
            mutant_id="M05_B",
            operator_id="M05",
            workflow="B",
            fault_class="identity",
            expected_mrs=("MR4",),
            description="Regenerate fresh op_id on Restore in Workflow B.",
            make_factories=lambda: _make_session_wrapper_factories("B", _M05BWorkflowB),
        ),
        MutantSpec(
            mutant_id="M06_A",
            operator_id="M06",
            workflow="A",
            fault_class="identity",
            expected_mrs=("MR3",),
            description="Skip owner/device authorization check on Restore in Workflow A.",
            make_factories=lambda: _make_session_wrapper_factories("A", _M06AWorkflowA),
        ),
        MutantSpec(
            mutant_id="M06_B",
            operator_id="M06",
            workflow="B",
            fault_class="identity",
            expected_mrs=("MR3",),
            description="Enforce strict device lock rejecting valid cross-device restore in Workflow B.",
            make_factories=lambda: _make_session_wrapper_factories("B", _M06BWorkflowB),
        ),
        MutantSpec(
            mutant_id="M07_A",
            operator_id="M07",
            workflow="A",
            fault_class="step_offset",
            expected_mrs=("MR1", "MR2"),
            description="Restore offsets progress backward to step k-1.",
            make_factories=lambda: _make_session_wrapper_factories("A", _M07AWorkflowA),
        ),
        MutantSpec(
            mutant_id="M08_A",
            operator_id="M08",
            workflow="A",
            fault_class="step_offset",
            expected_mrs=("MR1", "MR2"),
            description="Restore offsets progress forward to step k+1.",
            make_factories=lambda: _make_session_wrapper_factories("A", _M08AWorkflowA),
        ),
        MutantSpec(
            mutant_id="M09_B",
            operator_id="M09",
            workflow="B",
            fault_class="step_offset",
            expected_mrs=("MR1", "MR2"),
            description="Restore resets progress back to step 1.",
            make_factories=lambda: _make_session_wrapper_factories("B", _M09BWorkflowB),
        ),
        MutantSpec(
            mutant_id="M10_A",
            operator_id="M10",
            workflow="A",
            fault_class="step_offset",
            expected_mrs=("MR1",),
            description="Skip post-restore validation check, allowing submission with unvalidated declared=False.",
            make_factories=lambda: _make_session_wrapper_factories("A", _M10AWorkflowA),
        ),
        MutantSpec(
            mutant_id="M11_A",
            operator_id="M11",
            workflow="A",
            fault_class="multiplicity",
            expected_mrs=("MR4",),
            description="Reset effect_committed on Restore and re-submit with retry op_id in Workflow A.",
            make_factories=lambda: _make_session_wrapper_factories("A", _M11AWorkflowA),
        ),
        MutantSpec(
            mutant_id="M11_B",
            operator_id="M11",
            workflow="B",
            fault_class="multiplicity",
            expected_mrs=("MR4",),
            description="Reset effect_committed on Restore and re-charge payment with retry op_id in Workflow B.",
            make_factories=lambda: _make_session_wrapper_factories("B", _M11BWorkflowB),
        ),
        MutantSpec(
            mutant_id="M12_A",
            operator_id="M12",
            workflow="A",
            fault_class="multiplicity",
            expected_mrs=("MR4",),
            description="SubmissionStore disables op_id deduplication.",
            make_factories=_make_m12_a_factories,
        ),
        MutantSpec(
            mutant_id="M12_B",
            operator_id="M12",
            workflow="B",
            fault_class="multiplicity",
            expected_mrs=("MR4",),
            description="SQLiteLedger disables op_id deduplication on payment commit.",
            make_factories=_make_m12_b_factories,
        ),
        MutantSpec(
            mutant_id="M13_B",
            operator_id="M13",
            workflow="B",
            fault_class="multiplicity",
            expected_mrs=("MR2",),
            description="Repeated Save after Restore duplicates order line items and doubles total_amount.",
            make_factories=lambda: _make_session_wrapper_factories("B", _M13BWorkflowB),
        ),
        MutantSpec(
            mutant_id="M14_B",
            operator_id="M14",
            workflow="B",
            fault_class="dependency_connectivity",
            expected_mrs=("MR1",),
            description="Resumed session drops line-item references when committing order to SQLite.",
            make_factories=lambda: _make_session_wrapper_factories("B", _M14BWorkflowB),
        ),
        MutantSpec(
            mutant_id="M15_A",
            operator_id="M15",
            workflow="A",
            fault_class="dependency_connectivity",
            expected_mrs=("MR5",),
            description="Out-of-order component Restore (P before D) breaks step-to-data field references.",
            make_factories=lambda: _make_session_wrapper_factories("A", _M15AWorkflowA),
        ),
        MutantSpec(
            mutant_id="M16_B",
            operator_id="M16",
            workflow="B",
            fault_class="dependency_connectivity",
            expected_mrs=("MR1",),
            description="Pre-effect Save leaks an orphan zero-amount ledger entry in SQLite.",
            make_factories=lambda: _make_session_wrapper_factories("B", _M16BWorkflowB),
        ),
        MutantSpec(
            mutant_id="M17_A",
            operator_id="M17",
            workflow="A",
            fault_class="control_dependence",
            expected_mrs=("MR1",),
            description="Omit branch flag has_dependents from boundary component P.",
            make_factories=lambda: _make_session_wrapper_factories("A", _M17AWorkflowA),
        ),
        MutantSpec(
            mutant_id="M18_A",
            operator_id="M18",
            workflow="A",
            fault_class="schema_expiry_atomicity",
            expected_mrs=("MR1",),
            description="Save writes incompatible legacy v1 field names without migration on Restore.",
            make_factories=lambda: _make_session_wrapper_factories("A", _M18AWorkflowA),
        ),
        MutantSpec(
            mutant_id="M18_B_eq",
            operator_id="M18",
            workflow="B",
            fault_class="schema_expiry_atomicity",
            expected_mrs=("MR1",),
            description="Attach benign schema_version metadata ignored by Restore (equivalent candidate).",
            make_factories=lambda: _make_session_wrapper_factories("B", _M18BEqWorkflowB),
            is_equivalent_candidate=True,
        ),
        MutantSpec(
            mutant_id="M19_B",
            operator_id="M19",
            workflow="B",
            fault_class="schema_expiry_atomicity",
            expected_mrs=("MR1",),
            description="Non-atomic half-flushed Save drops items while retaining total_amount.",
            make_factories=lambda: _make_session_wrapper_factories("B", _M19BWorkflowB),
        ),
        MutantSpec(
            mutant_id="M20_A",
            operator_id="M20",
            workflow="A",
            fault_class="schema_expiry_atomicity",
            expected_mrs=("MR1",),
            description="Accept expired snapshot on Restore and record expired_session owner on commit.",
            make_factories=lambda: _make_session_wrapper_factories("A", _M20AWorkflowA),
        ),
        MutantSpec(
            mutant_id="M21_A",
            operator_id="M21",
            workflow="A",
            fault_class="schema_expiry_atomicity",
            expected_mrs=("MR2",),
            description="Stale initial draft overwrites newer boundary D on subsequent Save.",
            make_factories=lambda: _make_session_wrapper_factories("A", _M21AWorkflowA),
        ),
    ]
