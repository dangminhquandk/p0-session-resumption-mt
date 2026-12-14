"""Shared base contract and boundary-state configuration for Workflow SUTs."""

from __future__ import annotations

from abc import ABC, abstractmethod
import json
from typing import Any

BoundaryFlags = tuple[bool, bool, bool, bool]  # (use_I, use_D, use_P, use_R)

CONFIG_TO_FLAGS: dict[str, BoundaryFlags] = {
    "full": (True, True, True, True),
    "-I": (False, True, True, True),
    "-D": (True, False, True, True),
    "-P": (True, True, False, True),
    "-R": (True, True, True, False),
}

FAULT_CLASS_BY_CONFIG: dict[str, str] = {
    "full": "none",
    "-I": "identity_loss",
    "-D": "data_loss",
    "-P": "step_error",
    "-R": "duplicate_effect",
}


class WorkflowSUT(ABC):
    """Abstract base class for multi-step stateful workflow SUTs (A and B)."""

    workflow_id: str

    @abstractmethod
    def run_step(self, step_idx: int, payload: dict[str, Any], op_id: str | None = None) -> dict[str, Any]:
        """Execute a single workflow step deterministically using FakeClock."""

    @abstractmethod
    def get_next_step(self) -> int | None:
        """Return the next step index to execute based on session progress, or None if finished."""

    @abstractmethod
    def finalize_resumed_session(self) -> None:
        """Handle post-restore completion or pending effect flush when remaining steps == 0."""

    @abstractmethod
    def replay_effect(self, op_id: str | None = None) -> dict[str, Any]:
        """Replay an effect-bearing request (e.g. post-commit retry) with given or current op_id."""

    @abstractmethod
    def save(self, cut_k: int, flags: BoundaryFlags = (True, True, True, True)) -> dict[str, Any]:
        """Serialize boundary state B_k at cut_k according to (use_I, use_D, use_P, use_R)."""

    @abstractmethod
    def save_all(self) -> dict[str, Any]:
        """Serialize full live session state (B_k + event log + UI buffers + live context)."""

    @abstractmethod
    def save_all_structural(self) -> dict[str, Any]:
        """Serialize live structural session state without transient attachment/catalog buffers."""

    @abstractmethod
    def restore(self, snapshot: dict[str, Any], user_id: str, device_id: str) -> bool:
        """Restore boundary state onto a fresh session instance; return False if identity is rejected."""

    @abstractmethod
    def observe(self) -> dict[str, Any]:
        """Return raw observation dictionary before environment normalization."""

    @abstractmethod
    def observe_surface_ui(self) -> dict[str, Any]:
        """Return client-side surface UI state (current visible fields and step index) for B2 baseline."""

    @staticmethod
    def serialized_size_bytes(obj: dict[str, Any]) -> int:
        """Compute canonical compact UTF-8 JSON byte length."""
        return len(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8"))

    @staticmethod
    def json_roundtrip(obj: dict[str, Any]) -> dict[str, Any]:
        """Enforce strict JSON boundary isolation with zero shared mutable references."""
        return json.loads(json.dumps(obj, sort_keys=True))
