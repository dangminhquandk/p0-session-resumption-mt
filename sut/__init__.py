"""Systems Under Test (SUT) and reference workflow models."""

from __future__ import annotations

from typing import Any

from sut.base import CONFIG_TO_FLAGS, BoundaryFlags, WorkflowSUT
from sut.clock import FakeClock
from sut.reference import reference_observe, reference_workflow_a, reference_workflow_b
from sut.sqlite_ledger import SQLiteLedger
from sut.workflow_a import SubmissionStore, WorkflowA
from sut.workflow_b import WorkflowB

__all__ = [
    "WorkflowSUT",
    "BoundaryFlags",
    "CONFIG_TO_FLAGS",
    "FakeClock",
    "SubmissionStore",
    "WorkflowA",
    "SQLiteLedger",
    "WorkflowB",
    "reference_workflow_a",
    "reference_workflow_b",
    "reference_observe",
    "create_backend",
    "create_session",
]


def create_backend(
    workflow_id: str,
    input_data: dict[str, Any],
    clock: FakeClock,
) -> SubmissionStore | SQLiteLedger:
    """Create and seed the external state backend for workflow A or B."""
    del clock
    if workflow_id == "A":
        return SubmissionStore()

    if workflow_id == "B":
        ledger = SQLiteLedger()
        seed_src = input_data.get("seed_state", input_data)
        seeded_customers: set[str] = set()
        seeded_items: set[tuple[str, str]] = set()

        for cust in seed_src.get("customers", []):
            cid = str(cust["customer_id"])
            ledger.seed_customer(
                customer_id=cid,
                balance=float(cust.get("balance", 10000.0)),
                name=str(cust.get("name", "")),
                credit_limit=float(cust.get("credit_limit", 10000.0)),
            )
            seeded_customers.add(cid)

        for inv in seed_src.get("inventory", []):
            wh = str(inv["warehouse_id"])
            iid = str(inv["item_id"])
            ledger.seed_item(
                warehouse_id=wh,
                item_id=iid,
                stock=int(inv.get("stock", 100)),
                unit_price=float(inv.get("unit_price", 10.0)),
                item_name=str(inv.get("item_name", "")),
            )
            seeded_items.add((wh, iid))

        steps = input_data.get("steps", {})
        step1 = steps.get(1) or steps.get("1") or input_data.get("step_1") or input_data
        step2 = steps.get(2) or steps.get("2") or input_data.get("step_2") or input_data

        customer_id = step1.get("customer_id") if isinstance(step1, dict) else None
        warehouse_id = step1.get("warehouse_id") if isinstance(step1, dict) else None
        if customer_id and str(customer_id) not in seeded_customers:
            ledger.seed_customer(
                customer_id=str(customer_id),
                balance=float(input_data.get("initial_balance", step1.get("balance", 10000.0))),
                name=str(step1.get("customer_name", "")),
                credit_limit=float(input_data.get("credit_limit", 10000.0)),
            )

        items = step2.get("items", []) if isinstance(step2, dict) else []
        if warehouse_id and items:
            wh = str(warehouse_id)
            for it in items:
                iid = str(it["item_id"])
                if (wh, iid) not in seeded_items:
                    ledger.seed_item(
                        warehouse_id=wh,
                        item_id=iid,
                        stock=int(it.get("initial_stock", it.get("stock", 100))),
                        unit_price=float(it.get("unit_price", 10.0)),
                        item_name=str(it.get("item_name", "")),
                    )

        return ledger

    raise ValueError(f"Unsupported workflow_id: {workflow_id!r}")


def create_session(
    workflow_id: str,
    backend: SubmissionStore | SQLiteLedger,
    clock: FakeClock,
    user_id: str,
    device_id: str,
    session_seq: int = 0,
) -> WorkflowSUT:
    """Instantiate a fresh WorkflowA or WorkflowB session bound to ``backend``."""
    if workflow_id == "A":
        if not isinstance(backend, SubmissionStore):
            raise TypeError("Workflow A requires a SubmissionStore backend")
        return WorkflowA(
            store=backend,
            clock=clock,
            user_id=user_id,
            device_id=device_id,
            session_seq=session_seq,
        )
    if workflow_id == "B":
        if not isinstance(backend, SQLiteLedger):
            raise TypeError("Workflow B requires a SQLiteLedger backend")
        return WorkflowB(
            ledger=backend,
            clock=clock,
            user_id=user_id,
            device_id=device_id,
            session_seq=session_seq,
        )
    raise ValueError(f"Unsupported workflow_id: {workflow_id!r}")
