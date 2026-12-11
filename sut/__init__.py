"""Systems Under Test (SUT) and reference workflow models."""

from __future__ import annotations

from typing import Any

from sut.base import CONFIG_TO_FLAGS, BoundaryFlags, WorkflowSUT
from sut.clock import FakeClock
from sut.reference import reference_workflow_a
from sut.workflow_a import SubmissionStore, WorkflowA

__all__ = [
    "WorkflowSUT",
    "BoundaryFlags",
    "CONFIG_TO_FLAGS",
    "FakeClock",
    "SubmissionStore",
    "WorkflowA",
    "reference_workflow_a",
    "create_backend",
    "create_session",
]


def create_backend(
    workflow_id: str,
    input_data: dict[str, Any],
    clock: FakeClock,
) -> SubmissionStore:
    """Create the external state backend for Workflow A."""
    del input_data, clock
    if workflow_id == "A":
        return SubmissionStore()
    raise ValueError(f"Unsupported workflow_id at Step 2: {workflow_id!r}")


def create_session(
    workflow_id: str,
    backend: SubmissionStore,
    clock: FakeClock,
    user_id: str,
    device_id: str,
    session_seq: int = 0,
) -> WorkflowSUT:
    """Instantiate a fresh WorkflowA session bound to ``backend``."""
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
    raise ValueError(f"Unsupported workflow_id at Step 2: {workflow_id!r}")
