"""Shared mutant specification and fault-class registry (non-invasive wrappers over sut/)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from mr.relations import BackendFactory, SessionFactory

FAULT_CLASSES: tuple[str, ...] = (
    "data_loss",
    "identity",
    "step_offset",
    "multiplicity",
    "dependency_connectivity",
    "control_dependence",
    "schema_expiry_atomicity",
    "pattern_based",
)


@dataclass(frozen=True)
class MutantSpec:
    """Metadata and factory constructor for a single workflow mutant."""

    mutant_id: str
    operator_id: str
    workflow: str
    fault_class: str
    expected_mrs: tuple[str, ...]
    description: str
    make_factories: Callable[[], tuple[BackendFactory, SessionFactory]]
    is_equivalent_candidate: bool = False
