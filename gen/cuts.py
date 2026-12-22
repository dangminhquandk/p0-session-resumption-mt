"""Cut-point definitions and prefix execution helpers for Workflows A and B."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from sut.base import WorkflowSUT


@dataclass(frozen=True)
class CutPoint:
    """Valid interruption cut point and its semantic cut class."""

    cut_k: int
    cut_class: str


_CUTS_A_WITH_DEP: tuple[CutPoint, ...] = (
    CutPoint(1, "start"),
    CutPoint(2, "middle"),
    CutPoint(3, "middle"),
    CutPoint(4, "pre-effect"),
    CutPoint(5, "post-commit"),
)

_CUTS_A_NO_DEP: tuple[CutPoint, ...] = (
    CutPoint(1, "start"),
    CutPoint(3, "middle"),
    CutPoint(4, "pre-effect"),
    CutPoint(5, "post-commit"),
)

_CUTS_B: tuple[CutPoint, ...] = (
    CutPoint(1, "start"),
    CutPoint(2, "pre-effect"),
    CutPoint(3, "post-commit"),
)


def _resolve_has_dependents(input_data: dict[str, Any] | None) -> bool:
    """Resolve Workflow A branch flag consistently across top-level input and steps[1]."""
    if input_data is None:
        return True
    s1 = get_step_payload(input_data, 1)
    has_s1 = isinstance(s1, dict) and "has_dependents" in s1
    has_top = "has_dependents" in input_data
    if has_s1 and has_top and bool(s1["has_dependents"]) != bool(input_data["has_dependents"]):
        raise ValueError("Inconsistent has_dependents between input_data and steps[1]")
    if has_s1:
        return bool(s1["has_dependents"])
    if has_top:
        return bool(input_data["has_dependents"])
    return False


def get_valid_cuts(workflow_id: str, input_data: dict[str, Any] | None = None) -> list[CutPoint]:
    """Return valid cut points for ``workflow_id`` (filtered by branching if ``input_data`` given)."""
    if workflow_id == "A":
        if input_data is not None and not _resolve_has_dependents(input_data):
            return list(_CUTS_A_NO_DEP)
        return list(_CUTS_A_WITH_DEP)
    if workflow_id == "B":
        return list(_CUTS_B)
    raise ValueError(f"Unsupported workflow_id: {workflow_id!r}")


def steps_for_input(workflow_id: str, input_data: dict[str, Any]) -> list[int]:
    """Return the ordered list of step indices executed in a normal run of ``input_data``."""
    if workflow_id == "A":
        if _resolve_has_dependents(input_data):
            return [1, 2, 3, 4, 5]
        return [1, 3, 4, 5]
    if workflow_id == "B":
        return [1, 2, 3, 4]
    raise ValueError(f"Unsupported workflow_id: {workflow_id!r}")


def total_steps_for_input(workflow_id: str, input_data: dict[str, Any]) -> int:
    """Return total step count ``m`` required to complete ``input_data``."""
    return len(steps_for_input(workflow_id, input_data))


def get_step_payload(input_data: dict[str, Any], step_idx: int) -> dict[str, Any] | None:
    """Look up payload for ``step_idx`` supporting int or JSON-stringified dict keys."""
    steps = input_data.get("steps", {})
    if step_idx in steps:
        return steps[step_idx]
    str_key = str(step_idx)
    if str_key in steps:
        return steps[str_key]
    return None


def execute_prefix_steps(sut: WorkflowSUT, input_data: dict[str, Any], cut_k: int) -> int:
    """Execute workflow steps up to ``cut_k`` on ``sut`` and return count ``j`` executed."""
    workflow_id = sut.workflow_id
    valid_cuts = {cp.cut_k for cp in get_valid_cuts(workflow_id, input_data)}
    if cut_k not in valid_cuts:
        raise ValueError(
            f"Invalid cut_k={cut_k!r} for workflow={workflow_id!r}; valid={sorted(valid_cuts)}"
        )

    prefix = [step for step in steps_for_input(workflow_id, input_data) if step <= cut_k]
    for step_idx in prefix:
        payload = get_step_payload(input_data, step_idx)
        if payload is None:
            raise KeyError(f"Missing payload for step {step_idx} in input_data")
        sut.run_step(step_idx, payload)
    return len(prefix)


def validate_cuts_against_config(cfg: dict[str, Any]) -> None:
    """Validate that YAML ``workflows`` cut definitions match canonical generator cuts."""
    workflows = cfg.get("workflows", {})
    if not workflows:
        return

    expected_by_wf: dict[str, dict[int, str]] = {
        "A": {cp.cut_k: cp.cut_class for cp in _CUTS_A_WITH_DEP},
        "B": {cp.cut_k: cp.cut_class for cp in _CUTS_B},
    }
    for wf_id, expected_map in expected_by_wf.items():
        if wf_id not in workflows:
            continue
        raw_classes = workflows[wf_id].get("cut_classes", {})
        parsed = {int(k): str(v) for k, v in raw_classes.items()}
        if parsed != expected_map:
            raise ValueError(
                f"Config workflows.{wf_id}.cut_classes mismatch: expected {expected_map}, got {parsed}"
            )
        if wf_id == "A":
            n_no_dep = int(workflows["A"].get("valid_cuts_without_dependents", len(_CUTS_A_NO_DEP)))
            n_with_dep = int(workflows["A"].get("valid_cuts_with_dependents", len(_CUTS_A_WITH_DEP)))
            if n_no_dep != len(_CUTS_A_NO_DEP) or n_with_dep != len(_CUTS_A_WITH_DEP):
                raise ValueError(
                    f"Config workflows.A cut counts mismatch: got ({n_no_dep}, {n_with_dep}), "
                    f"expected ({len(_CUTS_A_NO_DEP)}, {len(_CUTS_A_WITH_DEP)})"
                )
        elif wf_id == "B":
            n_cuts = int(workflows["B"].get("valid_cuts", len(_CUTS_B)))
            if n_cuts != len(_CUTS_B):
                raise ValueError(f"Config workflows.B.valid_cuts mismatch: got {n_cuts}, expected {len(_CUTS_B)}")
