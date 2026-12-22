"""Metamorphic relations (MR1-MR5) and idempotence checkers for session resumption."""

from __future__ import annotations

from dataclasses import dataclass
import json
from typing import Any, Callable

from gen.cuts import (
    execute_prefix_steps,
    get_step_payload,
    get_valid_cuts,
    steps_for_input,
    total_steps_for_input,
)
from mr.normalize import diff_normalized_obs, json_values_equal, normalize_obs
from sut.base import BoundaryFlags, WorkflowSUT
from sut.clock import FakeClock
from sut.inspection import check_persistent_invariants, snapshot_persistent_state

BackendFactory = Callable[[str, dict[str, Any], FakeClock], Any]
SessionFactory = Callable[[str, Any, FakeClock, str, str, int], WorkflowSUT]


@dataclass
class CheckResult:
    """Outcome of a single metamorphic relation, oracle, or idempotence check."""

    killed: int
    mr_violated: str
    diff_fields: list[str]
    bk_bytes: int
    save_all_bytes: int
    details: str
    structural_bytes: int = 0
    workflow_executions: int = 0
    executed_steps: int = 0
    save_ops: int = 0
    restore_ops: int = 0

    @property
    def save_restore_ops(self) -> int:
        return self.save_ops + self.restore_ops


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


def _run_remaining_steps_counted(
    sut_post: WorkflowSUT,
    input_data: dict[str, Any],
    remaining: int,
) -> tuple[str | None, int]:
    """Execute up to ``remaining`` steps via ``get_next_step()``; return ``(error, executed_count)``."""
    count = 0
    for _ in range(remaining):
        next_step = sut_post.get_next_step()
        if next_step is None:
            break
        payload = get_step_payload(input_data, next_step)
        if payload is None:
            return (f"get_next_step() returned invalid step {next_step!r}", count)
        sut_post.run_step(next_step, payload)
        count += 1
    return (None, count)


def _run_remaining_steps(
    sut_post: WorkflowSUT,
    input_data: dict[str, Any],
    remaining: int,
) -> str | None:
    """Execute ``remaining`` steps via ``sut_post.get_next_step()``. Return error string or None."""
    err, _ = _run_remaining_steps_counted(sut_post, input_data, remaining)
    return err


def _compare_snapshots_idempotence(
    snap1: dict[str, Any],
    snap2: dict[str, Any],
    norm_level: str,
) -> list[str]:
    norm1 = normalize_obs(snap1, norm_level)
    norm2 = normalize_obs(snap2, norm_level)
    components = ("I", "D", "P", "R")
    if any(comp in norm1 or comp in norm2 for comp in components):
        diffs: list[str] = []
        for comp in components:
            if not json_values_equal(norm1.get(comp), norm2.get(comp)):
                diffs.append(f"idempotence_{comp}")
        return diffs
    return [f"idempotence_{field}" for field in diff_normalized_obs(norm1, norm2)]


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
        wf_execs = 2
        exec_steps = m + j
        snap = sut_pre.save(cut_k, flags)
        save_ops = 1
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
        restore_ops = 1
        if not accepted:
            return CheckResult(
                killed=1,
                mr_violated="MR1",
                diff_fields=["restore_rejected"],
                bk_bytes=bk_bytes,
                save_all_bytes=save_all_bytes,
                structural_bytes=structural_bytes,
                details=f"restore rejected valid user at cut_k={cut_k}",
                workflow_executions=wf_execs,
                executed_steps=exec_steps,
                save_ops=save_ops,
                restore_ops=restore_ops,
            )

        step_err, rem_steps = _run_remaining_steps_counted(sut_post, input_data, m - j)
        exec_steps += rem_steps
        if step_err is not None:
            return CheckResult(
                killed=1,
                mr_violated="MR1",
                diff_fields=["invalid_next_step"],
                bk_bytes=bk_bytes,
                save_all_bytes=save_all_bytes,
                structural_bytes=structural_bytes,
                details=step_err,
                workflow_executions=wf_execs,
                executed_steps=exec_steps,
                save_ops=save_ops,
                restore_ops=restore_ops,
            )
        term_diffs = ["workflow_not_terminated"] if sut_post.get_next_step() is not None else []
        sut_post.finalize_resumed_session()

        obs_post = sut_post.observe()
        inv_diffs = check_persistent_invariants(workflow_id, backend, obs_post)
        norm_w = normalize_obs(obs_w, norm_level)
        norm_post = normalize_obs(obs_post, norm_level)
        diffs = sorted(set(diff_normalized_obs(norm_w, norm_post) + inv_diffs + term_diffs))
        if diffs:
            return CheckResult(
                killed=1,
                mr_violated="MR1",
                diff_fields=diffs,
                bk_bytes=bk_bytes,
                save_all_bytes=save_all_bytes,
                structural_bytes=structural_bytes,
                details=f"MR1 mismatch at cut_k={cut_k}: {diffs}",
                workflow_executions=wf_execs,
                executed_steps=exec_steps,
                save_ops=save_ops,
                restore_ops=restore_ops,
            )
        return CheckResult(
            killed=0,
            mr_violated="",
            diff_fields=[],
            bk_bytes=bk_bytes,
            save_all_bytes=save_all_bytes,
            structural_bytes=structural_bytes,
            details=f"MR1 passed at cut_k={cut_k}",
            workflow_executions=wf_execs,
            executed_steps=exec_steps,
            save_ops=save_ops,
            restore_ops=restore_ops,
        )
    finally:
        _close_backend(backend)


def check_idempotence(
    workflow_id: str,
    input_data: dict[str, Any],
    cut_k: int,
    norm_level: str = "N3",
    clock_seed: int = 0,
    backend_factory: BackendFactory | None = None,
    session_factory: SessionFactory | None = None,
) -> CheckResult:
    """Lemma check: Save(Restore(Save(k))) preserves (I, D, P, R) and final Obs == W(x)."""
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
        user_id = input_data["user_id"]
        device_id = input_data["device_id"]

        sut_pre = sf(workflow_id, backend, clock, user_id, device_id, 0)
        j = execute_prefix_steps(sut_pre, input_data, cut_k)
        wf_execs = 2
        exec_steps = m + j
        s1 = sut_pre.save(cut_k)
        save_ops = 1
        restore_ops = 0
        bk_bytes = WorkflowSUT.serialized_size_bytes(s1)
        save_all_bytes = WorkflowSUT.serialized_size_bytes(sut_pre.save_all())
        structural_bytes = WorkflowSUT.serialized_size_bytes(sut_pre.save_all_structural())

        sut_r1 = sf(workflow_id, backend, clock, user_id, device_id, 1)
        restore_ops += 1
        if not sut_r1.restore(s1, user_id, device_id):
            return CheckResult(
                killed=1,
                mr_violated="IDEMPOTENCE",
                diff_fields=["restore_rejected"],
                bk_bytes=bk_bytes,
                save_all_bytes=save_all_bytes,
                structural_bytes=structural_bytes,
                details=f"r1 restore rejected at cut_k={cut_k}",
                workflow_executions=wf_execs,
                executed_steps=exec_steps,
                save_ops=save_ops,
                restore_ops=restore_ops,
            )
        s2 = sut_r1.save(cut_k)
        save_ops += 1

        sut_r2 = sf(workflow_id, backend, clock, user_id, device_id, 2)
        restore_ops += 1
        if not sut_r2.restore(s2, user_id, device_id):
            return CheckResult(
                killed=1,
                mr_violated="IDEMPOTENCE",
                diff_fields=["restore_rejected"],
                bk_bytes=bk_bytes,
                save_all_bytes=save_all_bytes,
                structural_bytes=structural_bytes,
                details=f"r2 restore rejected at cut_k={cut_k}",
                workflow_executions=wf_execs,
                executed_steps=exec_steps,
                save_ops=save_ops,
                restore_ops=restore_ops,
            )

        s3 = sut_r2.save(cut_k)
        save_ops += 1
        step_err, rem_steps = _run_remaining_steps_counted(sut_r2, input_data, m - j)
        exec_steps += rem_steps
        if step_err is not None:
            return CheckResult(
                killed=1,
                mr_violated="IDEMPOTENCE",
                diff_fields=["invalid_next_step"],
                bk_bytes=bk_bytes,
                save_all_bytes=save_all_bytes,
                structural_bytes=structural_bytes,
                details=step_err,
                workflow_executions=wf_execs,
                executed_steps=exec_steps,
                save_ops=save_ops,
                restore_ops=restore_ops,
            )
        term_diffs = ["workflow_not_terminated"] if sut_r2.get_next_step() is not None else []
        sut_r2.finalize_resumed_session()

        snap_diffs = sorted(
            set(
                _compare_snapshots_idempotence(s1, s2, norm_level)
                + _compare_snapshots_idempotence(s2, s3, norm_level)
            )
        )
        obs_r2 = sut_r2.observe()
        inv_diffs = check_persistent_invariants(workflow_id, backend, obs_r2)
        norm_w = normalize_obs(obs_w, norm_level)
        norm_r2 = normalize_obs(obs_r2, norm_level)
        obs_diffs = diff_normalized_obs(norm_w, norm_r2)
        all_diffs = sorted(set(snap_diffs + obs_diffs + inv_diffs + term_diffs))

        if all_diffs:
            return CheckResult(
                killed=1,
                mr_violated="IDEMPOTENCE",
                diff_fields=all_diffs,
                bk_bytes=bk_bytes,
                save_all_bytes=save_all_bytes,
                structural_bytes=structural_bytes,
                details=f"Idempotence failed at cut_k={cut_k}: {all_diffs}",
                workflow_executions=wf_execs,
                executed_steps=exec_steps,
                save_ops=save_ops,
                restore_ops=restore_ops,
            )
        return CheckResult(
            killed=0,
            mr_violated="",
            diff_fields=[],
            bk_bytes=bk_bytes,
            save_all_bytes=save_all_bytes,
            structural_bytes=structural_bytes,
            details=f"Idempotence passed at cut_k={cut_k}",
            workflow_executions=wf_execs,
            executed_steps=exec_steps,
            save_ops=save_ops,
            restore_ops=restore_ops,
        )
    finally:
        _close_backend(backend)


def check_mr2(
    workflow_id: str,
    input_data: dict[str, Any],
    cut_chain: list[int],
    flags: BoundaryFlags = (True, True, True, True),
    norm_level: str = "N3",
    clock_seed: int = 0,
    backend_factory: BackendFactory | None = None,
    session_factory: SessionFactory | None = None,
) -> CheckResult:
    """MR2: Repeated sequential pause-save-restore across ``cut_chain`` (including 0-cut base case) preserves Obs."""
    bf, sf = _resolve_factories(backend_factory, session_factory)
    if not cut_chain:
        obs_w, m_w = run_continuous(
            workflow_id,
            input_data,
            clock_seed=clock_seed,
            backend_factory=bf,
            session_factory=sf,
        )
        obs_0, m_0 = run_continuous(
            workflow_id,
            input_data,
            clock_seed=clock_seed,
            backend_factory=bf,
            session_factory=sf,
        )
        diffs = diff_normalized_obs(
            normalize_obs(obs_w, norm_level),
            normalize_obs(obs_0, norm_level),
        )
        return CheckResult(
            killed=1 if diffs else 0,
            mr_violated="MR2" if diffs else "",
            diff_fields=diffs,
            bk_bytes=0,
            save_all_bytes=0,
            structural_bytes=0,
            details="MR2 0-interruption base case",
            workflow_executions=2,
            executed_steps=m_w + m_0,
            save_ops=0,
            restore_ops=0,
        )

    if cut_chain != sorted(cut_chain):
        raise ValueError(f"cut_chain must be sorted non-decreasing, got {cut_chain!r}")

    valid_cut_set = {cp.cut_k for cp in get_valid_cuts(workflow_id, input_data)}
    invalid_cuts = [k for k in cut_chain if k not in valid_cut_set]
    if invalid_cuts:
        raise ValueError(
            f"Invalid cut(s) {invalid_cuts!r} in cut_chain={cut_chain!r} for workflow={workflow_id!r}; "
            f"valid={sorted(valid_cut_set)}"
        )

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
        user_id = input_data["user_id"]
        device_id = input_data["device_id"]
        valid_steps = steps_for_input(workflow_id, input_data)

        sut_curr = sf(workflow_id, backend, clock, user_id, device_id, 0)
        executed_count = 0
        wf_execs = 2
        exec_steps = m
        save_ops = 0
        restore_ops = 0
        bk_bytes = 0
        save_all_bytes = 0
        structural_bytes = 0

        for idx, cut_k in enumerate(cut_chain):
            target_j = len([s for s in valid_steps if s <= cut_k])
            delta = target_j - executed_count
            if idx == 0:
                executed_count = execute_prefix_steps(sut_curr, input_data, cut_k)
                exec_steps += executed_count
            else:
                step_err, step_cnt = _run_remaining_steps_counted(sut_curr, input_data, delta)
                exec_steps += step_cnt
                if step_err is not None:
                    return CheckResult(
                        killed=1,
                        mr_violated="MR2",
                        diff_fields=["invalid_next_step"],
                        bk_bytes=bk_bytes,
                        save_all_bytes=save_all_bytes,
                        structural_bytes=structural_bytes,
                        details=step_err,
                        workflow_executions=wf_execs,
                        executed_steps=exec_steps,
                        save_ops=save_ops,
                        restore_ops=restore_ops,
                    )
                executed_count = target_j

            snap = sut_curr.save(cut_k, flags)
            save_ops += 1
            bk_bytes = WorkflowSUT.serialized_size_bytes(snap)
            save_all_bytes = WorkflowSUT.serialized_size_bytes(sut_curr.save_all())
            structural_bytes = WorkflowSUT.serialized_size_bytes(sut_curr.save_all_structural())

            sut_next = sf(workflow_id, backend, clock, user_id, device_id, idx + 1)
            restore_ops += 1
            if not sut_next.restore(snap, user_id, device_id):
                return CheckResult(
                    killed=1,
                    mr_violated="MR2",
                    diff_fields=["restore_rejected"],
                    bk_bytes=bk_bytes,
                    save_all_bytes=save_all_bytes,
                    structural_bytes=structural_bytes,
                    details=f"MR2 restore rejected at cut_k={cut_k} (chain index {idx})",
                    workflow_executions=wf_execs,
                    executed_steps=exec_steps,
                    save_ops=save_ops,
                    restore_ops=restore_ops,
                )
            sut_curr = sut_next

        step_err, rem_steps = _run_remaining_steps_counted(sut_curr, input_data, m - executed_count)
        exec_steps += rem_steps
        if step_err is not None:
            return CheckResult(
                killed=1,
                mr_violated="MR2",
                diff_fields=["invalid_next_step"],
                bk_bytes=bk_bytes,
                save_all_bytes=save_all_bytes,
                structural_bytes=structural_bytes,
                details=step_err,
                workflow_executions=wf_execs,
                executed_steps=exec_steps,
                save_ops=save_ops,
                restore_ops=restore_ops,
            )
        term_diffs = ["workflow_not_terminated"] if sut_curr.get_next_step() is not None else []
        sut_curr.finalize_resumed_session()

        obs_post = sut_curr.observe()
        inv_diffs = check_persistent_invariants(workflow_id, backend, obs_post)
        norm_w = normalize_obs(obs_w, norm_level)
        norm_post = normalize_obs(obs_post, norm_level)
        diffs = sorted(set(diff_normalized_obs(norm_w, norm_post) + inv_diffs + term_diffs))
        if diffs:
            return CheckResult(
                killed=1,
                mr_violated="MR2",
                diff_fields=diffs,
                bk_bytes=bk_bytes,
                save_all_bytes=save_all_bytes,
                structural_bytes=structural_bytes,
                details=f"MR2 mismatch on cut_chain={cut_chain}: {diffs}",
                workflow_executions=wf_execs,
                executed_steps=exec_steps,
                save_ops=save_ops,
                restore_ops=restore_ops,
            )
        return CheckResult(
            killed=0,
            mr_violated="",
            diff_fields=[],
            bk_bytes=bk_bytes,
            save_all_bytes=save_all_bytes,
            structural_bytes=structural_bytes,
            details=f"MR2 passed on cut_chain={cut_chain}",
            workflow_executions=wf_execs,
            executed_steps=exec_steps,
            save_ops=save_ops,
            restore_ops=restore_ops,
        )
    finally:
        _close_backend(backend)


def check_mr3(
    workflow_id: str,
    input_data: dict[str, Any],
    cut_k: int,
    flags: BoundaryFlags = (True, True, True, True),
    norm_level: str = "N3",
    clock_seed: int = 0,
    backend_factory: BackendFactory | None = None,
    session_factory: SessionFactory | None = None,
) -> CheckResult:
    """MR3: Same-user alt_device_id succeeds; different other_user_id must be rejected."""
    bf, sf = _resolve_factories(backend_factory, session_factory)
    obs_w, m = run_continuous(
        workflow_id,
        input_data,
        clock_seed=clock_seed,
        backend_factory=bf,
        session_factory=sf,
    )

    # (a) Same user on alt_device_id must succeed and yield equivalent Obs.
    wf_execs = 2
    exec_steps = m
    save_ops = 0
    restore_ops = 0
    clock_a = _make_clock(clock_seed)
    backend_a = bf(workflow_id, input_data, clock_a)
    try:
        sut_pre_a = sf(
            workflow_id,
            backend_a,
            clock_a,
            input_data["user_id"],
            input_data["device_id"],
            0,
        )
        j = execute_prefix_steps(sut_pre_a, input_data, cut_k)
        exec_steps += j
        snap_a = sut_pre_a.save(cut_k, flags)
        save_ops += 1
        bk_bytes = WorkflowSUT.serialized_size_bytes(snap_a)
        save_all_bytes = WorkflowSUT.serialized_size_bytes(sut_pre_a.save_all())
        structural_bytes = WorkflowSUT.serialized_size_bytes(sut_pre_a.save_all_structural())

        sut_post_a = sf(
            workflow_id,
            backend_a,
            clock_a,
            input_data["user_id"],
            input_data["alt_device_id"],
            1,
        )
        restore_ops += 1
        if not sut_post_a.restore(snap_a, input_data["user_id"], input_data["alt_device_id"]):
            return CheckResult(
                killed=1,
                mr_violated="MR3",
                diff_fields=["alt_device_restore_rejected"],
                bk_bytes=bk_bytes,
                save_all_bytes=save_all_bytes,
                structural_bytes=structural_bytes,
                details=f"MR3 same-user alt_device_id restore rejected at cut_k={cut_k}",
                workflow_executions=wf_execs,
                executed_steps=exec_steps,
                save_ops=save_ops,
                restore_ops=restore_ops,
            )

        step_err, rem_steps = _run_remaining_steps_counted(sut_post_a, input_data, m - j)
        exec_steps += rem_steps
        if step_err is not None:
            return CheckResult(
                killed=1,
                mr_violated="MR3",
                diff_fields=["invalid_next_step"],
                bk_bytes=bk_bytes,
                save_all_bytes=save_all_bytes,
                structural_bytes=structural_bytes,
                details=step_err,
                workflow_executions=wf_execs,
                executed_steps=exec_steps,
                save_ops=save_ops,
                restore_ops=restore_ops,
            )
        term_diffs = ["workflow_not_terminated"] if sut_post_a.get_next_step() is not None else []
        sut_post_a.finalize_resumed_session()

        obs_a = sut_post_a.observe()
        inv_diffs_a = check_persistent_invariants(workflow_id, backend_a, obs_a)
        norm_w = normalize_obs(obs_w, norm_level)
        norm_a = normalize_obs(obs_a, norm_level)
        diffs_a = sorted(set(diff_normalized_obs(norm_w, norm_a) + inv_diffs_a + term_diffs))
        if diffs_a:
            return CheckResult(
                killed=1,
                mr_violated="MR3",
                diff_fields=diffs_a,
                bk_bytes=bk_bytes,
                save_all_bytes=save_all_bytes,
                structural_bytes=structural_bytes,
                details=f"MR3 cross-device obs mismatch at cut_k={cut_k}: {diffs_a}",
                workflow_executions=wf_execs,
                executed_steps=exec_steps,
                save_ops=save_ops,
                restore_ops=restore_ops,
            )
    finally:
        _close_backend(backend_a)

    # (b) Different user on both original device_id and other_device_id must be rejected without mutating persistent state.
    wf_execs += 1
    clock_b = _make_clock(clock_seed)
    backend_b = bf(workflow_id, input_data, clock_b)
    try:
        sut_pre_b = sf(
            workflow_id,
            backend_b,
            clock_b,
            input_data["user_id"],
            input_data["device_id"],
            0,
        )
        j_b = execute_prefix_steps(sut_pre_b, input_data, cut_k)
        exec_steps += j_b
        snap_b = sut_pre_b.save(cut_k, flags)
        save_ops += 1
        for attempt_idx, attempt_device in enumerate(
            (input_data["device_id"], input_data["alt_device_id"], input_data["other_device_id"]),
            start=1,
        ):
            sut_post_b = sf(
                workflow_id,
                backend_b,
                clock_b,
                input_data["other_user_id"],
                attempt_device,
                attempt_idx,
            )
            restore_ops += 1
            durable_before = snapshot_persistent_state(backend_b)
            try:
                accepted_b = sut_post_b.restore(
                    snap_b,
                    input_data["other_user_id"],
                    attempt_device,
                )
            except PermissionError:
                accepted_b = False

            durable_after = snapshot_persistent_state(backend_b)
            unauthorized_mutation = durable_before != durable_after
            if accepted_b or unauthorized_mutation:
                diffs_b: list[str] = []
                if accepted_b:
                    diffs_b.append("cross_user_restore_allowed")
                if unauthorized_mutation:
                    diffs_b.append("unauthorized_store_mutation")
                return CheckResult(
                    killed=1,
                    mr_violated="MR3",
                    diff_fields=sorted(diffs_b),
                    bk_bytes=bk_bytes,
                    save_all_bytes=save_all_bytes,
                    structural_bytes=structural_bytes,
                    details=(
                        f"MR3 unauthorized restore or persistent mutation for "
                        f"{input_data['other_user_id']} on {attempt_device} at cut_k={cut_k}"
                    ),
                    workflow_executions=wf_execs,
                    executed_steps=exec_steps,
                    save_ops=save_ops,
                    restore_ops=restore_ops,
                )

        return CheckResult(
            killed=0,
            mr_violated="",
            diff_fields=[],
            bk_bytes=bk_bytes,
            save_all_bytes=save_all_bytes,
            structural_bytes=structural_bytes,
            details=f"MR3 passed at cut_k={cut_k}",
            workflow_executions=wf_execs,
            executed_steps=exec_steps,
            save_ops=save_ops,
            restore_ops=restore_ops,
        )
    finally:
        _close_backend(backend_b)


def check_mr4(
    workflow_id: str,
    input_data: dict[str, Any],
    cut_k: int,
    flags: BoundaryFlags = (True, True, True, True),
    norm_level: str = "N3",
    clock_seed: int = 0,
    backend_factory: BackendFactory | None = None,
    session_factory: SessionFactory | None = None,
) -> CheckResult:
    """MR4: Replaying effect-bearing request with resumed op_id must not duplicate effects."""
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
        user_id = input_data["user_id"]
        device_id = input_data["device_id"]

        sut_pre = sf(workflow_id, backend, clock, user_id, device_id, 0)
        j = execute_prefix_steps(sut_pre, input_data, cut_k)
        wf_execs = 2
        exec_steps = m + j
        snap = sut_pre.save(cut_k, flags)
        save_ops = 1
        bk_bytes = WorkflowSUT.serialized_size_bytes(snap)
        save_all_bytes = WorkflowSUT.serialized_size_bytes(sut_pre.save_all())
        structural_bytes = WorkflowSUT.serialized_size_bytes(sut_pre.save_all_structural())

        sut_post = sf(workflow_id, backend, clock, user_id, device_id, 1)
        restore_ops = 1
        if not sut_post.restore(snap, user_id, device_id):
            return CheckResult(
                killed=1,
                mr_violated="MR4",
                diff_fields=["restore_rejected"],
                bk_bytes=bk_bytes,
                save_all_bytes=save_all_bytes,
                structural_bytes=structural_bytes,
                details=f"MR4 restore rejected valid user at cut_k={cut_k}",
                workflow_executions=wf_execs,
                executed_steps=exec_steps,
                save_ops=save_ops,
                restore_ops=restore_ops,
            )

        step_err, rem_steps = _run_remaining_steps_counted(sut_post, input_data, m - j)
        exec_steps += rem_steps
        if step_err is not None:
            return CheckResult(
                killed=1,
                mr_violated="MR4",
                diff_fields=["invalid_next_step"],
                bk_bytes=bk_bytes,
                save_all_bytes=save_all_bytes,
                structural_bytes=structural_bytes,
                details=step_err,
                workflow_executions=wf_execs,
                executed_steps=exec_steps,
                save_ops=save_ops,
                restore_ops=restore_ops,
            )
        term_diffs = ["workflow_not_terminated"] if sut_post.get_next_step() is not None else []
        sut_post.finalize_resumed_session()
        before_replay = normalize_obs(sut_post.observe(), norm_level)
        sut_post.replay_effect()
        sut_post.replay_effect()
        exec_steps += 2

        obs_after = sut_post.observe()
        inv_diffs = check_persistent_invariants(workflow_id, backend, obs_after)
        norm_w = normalize_obs(obs_w, norm_level)
        norm_post = normalize_obs(obs_after, norm_level)
        diffs = sorted(
            set(
                diff_normalized_obs(norm_w, norm_post)
                + diff_normalized_obs(before_replay, norm_post)
                + inv_diffs
                + term_diffs
            )
        )
        if diffs:
            return CheckResult(
                killed=1,
                mr_violated="MR4",
                diff_fields=diffs,
                bk_bytes=bk_bytes,
                save_all_bytes=save_all_bytes,
                structural_bytes=structural_bytes,
                details=f"MR4 replay_effect caused divergence at cut_k={cut_k}: {diffs}",
                workflow_executions=wf_execs,
                executed_steps=exec_steps,
                save_ops=save_ops,
                restore_ops=restore_ops,
            )
        return CheckResult(
            killed=0,
            mr_violated="",
            diff_fields=[],
            bk_bytes=bk_bytes,
            save_all_bytes=save_all_bytes,
            structural_bytes=structural_bytes,
            details=f"MR4 passed at cut_k={cut_k}",
            workflow_executions=wf_execs,
            executed_steps=exec_steps,
            save_ops=save_ops,
            restore_ops=restore_ops,
        )
    finally:
        _close_backend(backend)


def is_mr5_applicable(flags: BoundaryFlags = (True, True, True, True)) -> bool:
    """MR5 applies when at least two independent boundary components in (I, D, P, R) are present."""
    return sum(1 for flag in flags if flag) >= 2


def reorder_boundary_snapshot(
    snapshot: dict[str, Any],
    component_order: tuple[str, ...] = ("R", "P", "I", "D"),
) -> dict[str, Any]:
    """Permute boundary component key order and reverse nested dict keys across JSON roundtrip."""
    reordered: dict[str, Any] = {}
    ordered_keys = [k for k in component_order if k in snapshot]
    remaining_keys = [k for k in reversed(list(snapshot.keys())) if k not in ordered_keys]
    for key in ordered_keys + remaining_keys:
        val = snapshot[key]
        if isinstance(val, dict):
            reordered[key] = {sk: val[sk] for sk in reversed(list(val.keys()))}
        else:
            reordered[key] = val
    return json.loads(json.dumps(reordered, sort_keys=False))


def check_mr5(
    workflow_id: str,
    input_data: dict[str, Any],
    cut_k: int,
    flags: BoundaryFlags = (True, True, True, True),
    norm_level: str = "N3",
    clock_seed: int = 0,
    component_order: tuple[str, ...] = ("R", "P", "I", "D"),
    backend_factory: BackendFactory | None = None,
    session_factory: SessionFactory | None = None,
) -> CheckResult:
    """MR5: Reordering independent boundary components on Restore preserves Obs == W(x)."""
    if not is_mr5_applicable(flags):
        raise ValueError(
            f"MR5 precondition violated: requires >= 2 enabled boundary components, got flags={flags!r}"
        )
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
        user_id = input_data["user_id"]
        device_id = input_data["device_id"]

        sut_pre = sf(workflow_id, backend, clock, user_id, device_id, 0)
        j = execute_prefix_steps(sut_pre, input_data, cut_k)
        wf_execs = 2
        exec_steps = m + j
        snap = sut_pre.save(cut_k, flags)
        save_ops = 1
        bk_bytes = WorkflowSUT.serialized_size_bytes(snap)
        save_all_bytes = WorkflowSUT.serialized_size_bytes(sut_pre.save_all())
        structural_bytes = WorkflowSUT.serialized_size_bytes(sut_pre.save_all_structural())

        perm_snap = reorder_boundary_snapshot(snap, component_order=component_order)
        sut_post = sf(workflow_id, backend, clock, user_id, device_id, 1)
        restore_ops = 1
        if not sut_post.restore(perm_snap, user_id, device_id):
            return CheckResult(
                killed=1,
                mr_violated="MR5",
                diff_fields=["restore_rejected"],
                bk_bytes=bk_bytes,
                save_all_bytes=save_all_bytes,
                structural_bytes=structural_bytes,
                details=f"MR5 restore rejected valid user at cut_k={cut_k}",
                workflow_executions=wf_execs,
                executed_steps=exec_steps,
                save_ops=save_ops,
                restore_ops=restore_ops,
            )

        step_err, rem_steps = _run_remaining_steps_counted(sut_post, input_data, m - j)
        exec_steps += rem_steps
        if step_err is not None:
            return CheckResult(
                killed=1,
                mr_violated="MR5",
                diff_fields=["invalid_next_step"],
                bk_bytes=bk_bytes,
                save_all_bytes=save_all_bytes,
                structural_bytes=structural_bytes,
                details=step_err,
                workflow_executions=wf_execs,
                executed_steps=exec_steps,
                save_ops=save_ops,
                restore_ops=restore_ops,
            )
        term_diffs = ["workflow_not_terminated"] if sut_post.get_next_step() is not None else []
        sut_post.finalize_resumed_session()

        obs_post = sut_post.observe()
        inv_diffs = check_persistent_invariants(workflow_id, backend, obs_post)
        norm_w = normalize_obs(obs_w, norm_level)
        norm_post = normalize_obs(obs_post, norm_level)
        diffs = sorted(set(diff_normalized_obs(norm_w, norm_post) + inv_diffs + term_diffs))
        if diffs:
            return CheckResult(
                killed=1,
                mr_violated="MR5",
                diff_fields=diffs,
                bk_bytes=bk_bytes,
                save_all_bytes=save_all_bytes,
                structural_bytes=structural_bytes,
                details=f"MR5 component reordering mismatch at cut_k={cut_k}: {diffs}",
                workflow_executions=wf_execs,
                executed_steps=exec_steps,
                save_ops=save_ops,
                restore_ops=restore_ops,
            )
        return CheckResult(
            killed=0,
            mr_violated="",
            diff_fields=[],
            bk_bytes=bk_bytes,
            save_all_bytes=save_all_bytes,
            structural_bytes=structural_bytes,
            details=f"MR5 passed at cut_k={cut_k}",
            workflow_executions=wf_execs,
            executed_steps=exec_steps,
            save_ops=save_ops,
            restore_ops=restore_ops,
        )
    finally:
        _close_backend(backend)
