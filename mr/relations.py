"""MR1 (single-cut equivalence) checker for the 10-11/12/2026 milestone."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from gen.cuts import execute_prefix_steps, get_step_payload, steps_for_input
from mr.normalize import diff_normalized_obs, normalize_obs
from sut.base import BoundaryFlags, WorkflowSUT
from sut.clock import FakeClock

BackendFactory = Callable[[str, dict[str, Any], FakeClock], Any]
SessionFactory = Callable[[str, Any, FakeClock, str, str, int], WorkflowSUT]


@dataclass
class CheckResult:
    """Outcome of a single MR1 check."""

    killed: int
    mr_violated: str
    diff_fields: list[str]
    bk_bytes: int
    save_all_bytes: int
    details: str
    structural_bytes: int = 0


def _resolve_factories(
    backend_factory: BackendFactory | None,
    session_factory: SessionFactory | None,
) -> tuple[BackendFactory, SessionFactory]:
    if backend_factory is None or session_factory is None:
        import sut as sut_pkg

        if backend_factory is None:
            backend_factory = sut_pkg.create_backend
        if session_factory is None:
            session_factory = sut_pkg.create_session
    return backend_factory, session_factory


def _make_clock(clock_seed: int = 0) -> FakeClock:
    clock = FakeClock()
    if clock_seed:
        clock.advance(clock_seed % 86400)
    return clock


def _close_backend(backend: Any) -> None:
    """Close backend connections (e.g., SQLiteLedger) deterministically if supported."""
    close_fn = getattr(backend, "close", None)
    if callable(close_fn):
        close_fn()


def _run_remaining_steps(
    sut_post: WorkflowSUT,
    input_data: dict[str, Any],
    remaining: int,
) -> str | None:
    """Execute ``remaining`` steps via ``sut_post.get_next_step()``. Return error string or None."""
    for _ in range(remaining):
        next_step = sut_post.get_next_step()
        if next_step is None:
            break
        payload = get_step_payload(input_data, next_step)
        if payload is None:
            return f"get_next_step() returned invalid step {next_step!r}"
        sut_post.run_step(next_step, payload)
    return None


def run_continuous(
    workflow_id: str,
    input_data: dict[str, Any],
    clock_seed: int = 0,
    backend_factory: BackendFactory | None = None,
    session_factory: SessionFactory | None = None,
) -> tuple[dict[str, Any], int]:
    """Run ``W(x)`` continuously without interruption; return ``(raw_obs, total_steps)``."""
    bf, sf = _resolve_factories(backend_factory, session_factory)
    clock = _make_clock(clock_seed)
    backend = bf(workflow_id, input_data, clock)
    try:
        sut = sf(
            workflow_id,
            backend,
            clock,
            input_data["user_id"],
            input_data["device_id"],
            0,
        )
        steps = steps_for_input(workflow_id, input_data)
        for step_idx in steps:
            payload = get_step_payload(input_data, step_idx)
            if payload is None:
                raise KeyError(f"Missing payload for step {step_idx} in input_data")
            sut.run_step(step_idx, payload)
        return sut.observe(), len(steps)
    finally:
        _close_backend(backend)


def check_mr1(
    workflow_id: str,
    input_data: dict[str, Any],
    cut_k: int,
    flags: BoundaryFlags = (True, True, True, True),
    norm_level: str = "N3",
    clock_seed: int = 0,
    backend_factory: BackendFactory | None = None,
    session_factory: SessionFactory | None = None,
) -> CheckResult:
    """MR1: Single-cut equivalence Norm(Obs(Resume_k(x))) == Norm(Obs(W(x)))."""
    bf, sf = _resolve_factories(backend_factory, session_factory)
    obs_w, m = run_continuous(
        workflow_id,
        input_data,
        clock_seed=clock_seed,
        backend_factory=bf,
        session_factory=sf,
    )

    clock = _make_clock(clock_seed)
    backend = bf(workflow_id, input_data, clock)
    try:
        sut_pre = sf(
            workflow_id,
            backend,
            clock,
            input_data["user_id"],
            input_data["device_id"],
            0,
        )
        j = execute_prefix_steps(sut_pre, input_data, cut_k)
        snap = sut_pre.save(cut_k, flags)
        full_dump = sut_pre.save_all()
        structural_dump = sut_pre.save_all_structural()
        bk_bytes = WorkflowSUT.serialized_size_bytes(snap)
        save_all_bytes = WorkflowSUT.serialized_size_bytes(full_dump)
        structural_bytes = WorkflowSUT.serialized_size_bytes(structural_dump)

        sut_post = sf(
            workflow_id,
            backend,
            clock,
            input_data["user_id"],
            input_data["device_id"],
            1,
        )
        accepted = sut_post.restore(snap, input_data["user_id"], input_data["device_id"])
        if not accepted:
            return CheckResult(
                killed=1,
                mr_violated="MR1",
                diff_fields=["restore_rejected"],
                bk_bytes=bk_bytes,
                save_all_bytes=save_all_bytes,
                structural_bytes=structural_bytes,
                details=f"restore rejected valid user at cut_k={cut_k}",
            )

        step_err = _run_remaining_steps(sut_post, input_data, m - j)
        if step_err is not None:
            return CheckResult(
                killed=1,
                mr_violated="MR1",
                diff_fields=["invalid_next_step"],
                bk_bytes=bk_bytes,
                save_all_bytes=save_all_bytes,
                structural_bytes=structural_bytes,
                details=step_err,
            )
        sut_post.finalize_resumed_session()

        norm_w = normalize_obs(obs_w, norm_level)
        norm_post = normalize_obs(sut_post.observe(), norm_level)
        diffs = diff_normalized_obs(norm_w, norm_post)
        if diffs:
            return CheckResult(
                killed=1,
                mr_violated="MR1",
                diff_fields=diffs,
                bk_bytes=bk_bytes,
                save_all_bytes=save_all_bytes,
                structural_bytes=structural_bytes,
                details=f"MR1 mismatch at cut_k={cut_k}: {diffs}",
            )
        return CheckResult(
            killed=0,
            mr_violated="",
            diff_fields=[],
            bk_bytes=bk_bytes,
            save_all_bytes=save_all_bytes,
            structural_bytes=structural_bytes,
            details=f"MR1 passed at cut_k={cut_k}",
        )
    finally:
        _close_backend(backend)
