"""Baseline comparators (B1 end-to-end, B2 DLD-style, B4 single-MR) and MR suite runner."""

from __future__ import annotations

from dataclasses import dataclass
import time
from typing import Any

from gen.cuts import execute_prefix_steps, get_valid_cuts, steps_for_input
from gen.schedules import InterruptionSchedule, generate_b5_schedules, generate_s1_schedules
from mr.normalize import diff_normalized_obs, normalize_obs
from mr.relations import (
    BackendFactory,
    CheckResult,
    SessionFactory,
    _close_backend,
    _make_clock,
    _resolve_factories,
    _run_remaining_steps_counted,
    check_mr1,
    check_mr2,
    check_mr3,
    check_mr4,
    check_mr5,
    run_continuous,
)
from sut.inspection import check_persistent_invariants
from sut.reference import reference_observe

CONFIG_ACTIVE_MRS: dict[str, tuple[str, ...]] = {
    "MR": ("MR1", "MR2", "MR3", "MR4", "MR5"),
    "B4": ("MR1",),
    "MR_no_MR2": ("MR1", "MR3", "MR4", "MR5"),
    "MR_no_MR3": ("MR1", "MR2", "MR4", "MR5"),
    "MR_no_MR4": ("MR1", "MR2", "MR3", "MR5"),
    "MR_no_MR5": ("MR1", "MR2", "MR3", "MR4"),
}


@dataclass(frozen=True)
class EvalOutcome:
    """Aggregated evaluation result for one (config, target) run under a fixed budget."""

    config: str
    strategy: str
    workflow_id: str
    killed: int
    runs_executed: int
    runs_to_kill: int
    mr_violated: str
    diff_fields: list[str]
    schedule_id: str
    cut_k: str
    cut_class: str
    n_interrupts: int
    elapsed_ms: float
    workflow_executions: int = 0
    executed_steps: int = 0
    save_ops: int = 0
    restore_ops: int = 0
    save_restore_ops: int = 0


def execute_mr_schedule(
    sched: InterruptionSchedule,
    backend_factory: BackendFactory | None = None,
    session_factory: SessionFactory | None = None,
    norm_level: str = "N3",
) -> CheckResult:
    """Execute a single ``InterruptionSchedule`` against ``MR1``..``MR5``."""
    if len(sched.cut_chain) == 0 or sched.n_interrupts == 0:
        return check_mr2(
            sched.workflow_id,
            sched.input_data,
            [],
            norm_level=norm_level,
            clock_seed=sched.clock_seed,
            backend_factory=backend_factory,
            session_factory=session_factory,
        )
    if sched.mr_name == "MR1":
        return check_mr1(
            sched.workflow_id,
            sched.input_data,
            sched.cut_chain[0],
            norm_level=norm_level,
            clock_seed=sched.clock_seed,
            backend_factory=backend_factory,
            session_factory=session_factory,
        )
    if sched.mr_name == "MR2":
        return check_mr2(
            sched.workflow_id,
            sched.input_data,
            list(sched.cut_chain),
            norm_level=norm_level,
            clock_seed=sched.clock_seed,
            backend_factory=backend_factory,
            session_factory=session_factory,
        )
    if sched.mr_name == "MR3":
        return check_mr3(
            sched.workflow_id,
            sched.input_data,
            sched.cut_chain[0],
            norm_level=norm_level,
            clock_seed=sched.clock_seed,
            backend_factory=backend_factory,
            session_factory=session_factory,
        )
    if sched.mr_name == "MR4":
        return check_mr4(
            sched.workflow_id,
            sched.input_data,
            sched.cut_chain[0],
            norm_level=norm_level,
            clock_seed=sched.clock_seed,
            backend_factory=backend_factory,
            session_factory=session_factory,
        )
    if sched.mr_name == "MR5":
        return check_mr5(
            sched.workflow_id,
            sched.input_data,
            sched.cut_chain[0],
            norm_level=norm_level,
            clock_seed=sched.clock_seed,
            backend_factory=backend_factory,
            session_factory=session_factory,
        )
    raise ValueError(f"Unsupported MR schedule relation: {sched.mr_name!r}")


def check_b1_end_to_end(
    workflow_id: str,
    input_data: dict[str, Any],
    clock_seed: int = 0,
    mutant_backend_factory: BackendFactory | None = None,
    mutant_session_factory: SessionFactory | None = None,
    norm_level: str = "N3",
) -> CheckResult:
    """B1: Uninterrupted end-to-end execution compared against golden reference run."""
    obs_gold, m_gold = run_continuous(
        workflow_id,
        input_data,
        clock_seed=clock_seed,
    )
    obs_target, m_target = run_continuous(
        workflow_id,
        input_data,
        clock_seed=clock_seed,
        backend_factory=mutant_backend_factory,
        session_factory=mutant_session_factory,
    )
    norm_gold = normalize_obs(obs_gold, norm_level)
    norm_target = normalize_obs(obs_target, norm_level)
    diffs = diff_normalized_obs(norm_gold, norm_target)
    if diffs:
        return CheckResult(
            killed=1,
            mr_violated="B1",
            diff_fields=diffs,
            bk_bytes=0,
            save_all_bytes=0,
            details=f"B1 end-to-end divergence: {diffs}",
            workflow_executions=2,
            executed_steps=m_gold + m_target,
            save_ops=0,
            restore_ops=0,
        )
    return CheckResult(
        killed=0,
        mr_violated="",
        diff_fields=[],
        bk_bytes=0,
        save_all_bytes=0,
        details="B1 passed",
        workflow_executions=2,
        executed_steps=m_gold + m_target,
        save_ops=0,
        restore_ops=0,
    )


def check_b2_dld_style(
    workflow_id: str,
    input_data: dict[str, Any],
    cut_k: int,
    clock_seed: int = 0,
    backend_factory: BackendFactory | None = None,
    session_factory: SessionFactory | None = None,
    norm_level: str = "N3",
) -> CheckResult:
    """B2: Data-Loss-Detector-style 2x neutral interruption on same user/device comparing surface UI."""
    bf, sf = _resolve_factories(backend_factory, session_factory)
    clock = _make_clock(clock_seed)
    backend = bf(workflow_id, input_data, clock)
    try:
        user_id = input_data["user_id"]
        device_id = input_data["device_id"]

        s0 = sf(workflow_id, backend, clock, user_id, device_id, 0)
        j = execute_prefix_steps(s0, input_data, cut_k)
        ui_before = s0.observe_surface_ui()

        snap1 = s0.save(cut_k)
        s1 = sf(workflow_id, backend, clock, user_id, device_id, 1)
        if not s1.restore(snap1, user_id, device_id):
            return CheckResult(
                killed=1,
                mr_violated="B2",
                diff_fields=["restore_rejected"],
                bk_bytes=0,
                save_all_bytes=0,
                details=f"B2 restore #1 rejected at cut_k={cut_k}",
                workflow_executions=1,
                executed_steps=j,
                save_ops=1,
                restore_ops=1,
            )

        snap2 = s1.save(cut_k)
        s2 = sf(workflow_id, backend, clock, user_id, device_id, 2)
        if not s2.restore(snap2, user_id, device_id):
            return CheckResult(
                killed=1,
                mr_violated="B2",
                diff_fields=["restore_rejected"],
                bk_bytes=0,
                save_all_bytes=0,
                details=f"B2 restore #2 rejected at cut_k={cut_k}",
                workflow_executions=1,
                executed_steps=j,
                save_ops=2,
                restore_ops=2,
            )

        ui_after = s2.observe_surface_ui()
        norm_before = normalize_obs(ui_before, norm_level)
        norm_after = normalize_obs(ui_after, norm_level)
        diffs = diff_normalized_obs(norm_before, norm_after)
        if diffs:
            return CheckResult(
                killed=1,
                mr_violated="B2",
                diff_fields=diffs,
                bk_bytes=0,
                save_all_bytes=0,
                details=f"B2 surface UI mismatch at cut_k={cut_k}: {diffs}",
                workflow_executions=1,
                executed_steps=j,
                save_ops=2,
                restore_ops=2,
            )
        return CheckResult(
            killed=0,
            mr_violated="",
            diff_fields=[],
            bk_bytes=0,
            save_all_bytes=0,
            details=f"B2 passed at cut_k={cut_k}",
            workflow_executions=1,
            executed_steps=j,
            save_ops=2,
            restore_ops=2,
        )
    finally:
        _close_backend(backend)


def check_b5_interrupted_e2e_ref(
    workflow_id: str,
    input_data: dict[str, Any],
    cut_chain: list[int],
    clock_seed: int = 0,
    backend_factory: BackendFactory | None = None,
    session_factory: SessionFactory | None = None,
    norm_level: str = "N3",
) -> CheckResult:
    """B5: Actively interrupted E2E execution compared against independent reference oracle.

    Executes only ONE workflow trajectory per check (no continuous W(x) baseline run),
    because ``reference_observe`` serves as the pre-built domain specification oracle.
    """
    bf, sf = _resolve_factories(backend_factory, session_factory)
    valid_cut_set = {cp.cut_k for cp in get_valid_cuts(workflow_id, input_data)}
    invalid_cuts = [k for k in cut_chain if k not in valid_cut_set]
    if invalid_cuts or cut_chain != sorted(cut_chain):
        raise ValueError(f"Invalid cut_chain={cut_chain!r} for workflow={workflow_id!r}")

    ref_norm = normalize_obs(reference_observe(workflow_id, input_data), norm_level)
    valid_steps = steps_for_input(workflow_id, input_data)
    m = len(valid_steps)

    clock = _make_clock(clock_seed)
    backend = bf(workflow_id, input_data, clock)
    try:
        user_id = input_data["user_id"]
        device_id = input_data["device_id"]
        sut_curr = sf(workflow_id, backend, clock, user_id, device_id, 0)
        executed_count = 0
        exec_steps = 0
        save_ops = 0
        restore_ops = 0

        for idx, cut_k in enumerate(cut_chain):
            target_j = sum(1 for s in valid_steps if s <= cut_k)
            if idx == 0:
                executed_count = execute_prefix_steps(sut_curr, input_data, cut_k)
                exec_steps += executed_count
            else:
                step_err, step_cnt = _run_remaining_steps_counted(
                    sut_curr,
                    input_data,
                    target_j - executed_count,
                )
                exec_steps += step_cnt
                if step_err is not None:
                    return CheckResult(
                        killed=1,
                        mr_violated="B5",
                        diff_fields=["invalid_next_step"],
                        bk_bytes=0,
                        save_all_bytes=0,
                        details=step_err,
                        workflow_executions=1,
                        executed_steps=exec_steps,
                        save_ops=save_ops,
                        restore_ops=restore_ops,
                    )
                executed_count = target_j

            snap = sut_curr.save(cut_k)
            save_ops += 1
            sut_next = sf(workflow_id, backend, clock, user_id, device_id, idx + 1)
            restore_ops += 1
            if not sut_next.restore(snap, user_id, device_id):
                return CheckResult(
                    killed=1,
                    mr_violated="B5",
                    diff_fields=["restore_rejected"],
                    bk_bytes=0,
                    save_all_bytes=0,
                    details=f"B5 restore rejected at cut_k={cut_k}",
                    workflow_executions=1,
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
                mr_violated="B5",
                diff_fields=["invalid_next_step"],
                bk_bytes=0,
                save_all_bytes=0,
                details=step_err,
                workflow_executions=1,
                executed_steps=exec_steps,
                save_ops=save_ops,
                restore_ops=restore_ops,
            )
        term_diffs = ["workflow_not_terminated"] if sut_curr.get_next_step() is not None else []
        sut_curr.finalize_resumed_session()

        obs_curr = sut_curr.observe()
        inv_diffs = check_persistent_invariants(workflow_id, backend, obs_curr)
        norm_post = normalize_obs(obs_curr, norm_level)
        diffs = sorted(set(diff_normalized_obs(ref_norm, norm_post) + inv_diffs + term_diffs))
        if diffs:
            return CheckResult(
                killed=1,
                mr_violated="B5",
                diff_fields=diffs,
                bk_bytes=0,
                save_all_bytes=0,
                details=f"B5 reference oracle mismatch on cut_chain={cut_chain}: {diffs}",
                workflow_executions=1,
                executed_steps=exec_steps,
                save_ops=save_ops,
                restore_ops=restore_ops,
            )
        return CheckResult(
            killed=0,
            mr_violated="",
            diff_fields=[],
            bk_bytes=0,
            save_all_bytes=0,
            details=f"B5 passed on cut_chain={cut_chain}",
            workflow_executions=1,
            executed_steps=exec_steps,
            save_ops=save_ops,
            restore_ops=restore_ops,
        )
    finally:
        _close_backend(backend)


def evaluate_config_on_target(
    config_name: str,
    workflow_id: str,
    inputs: list[dict[str, Any]],
    budget: int,
    seed: int,
    backend_factory: BackendFactory | None = None,
    session_factory: SessionFactory | None = None,
    norm_level: str = "N3",
) -> EvalOutcome:
    """Run ``config_name`` up to ``budget`` runs, stopping at the first kill."""
    if config_name not in ("B1", "B2", "B5") and config_name not in CONFIG_ACTIVE_MRS:
        raise ValueError(f"Unsupported evaluation config: {config_name!r}")
    if budget < 0:
        raise ValueError(f"budget must be >= 0, got {budget!r}")

    t0 = time.perf_counter()

    if budget == 0 or not inputs:
        return EvalOutcome(
            config=config_name,
            strategy="none" if config_name == "B1" else ("S2" if config_name == "B5" else "S1"),
            workflow_id=workflow_id,
            killed=0,
            runs_executed=0,
            runs_to_kill=0,
            mr_violated="",
            diff_fields=[],
            schedule_id=f"{config_name.lower()}_{workflow_id}_empty",
            cut_k="none",
            cut_class="none",
            n_interrupts=0,
            elapsed_ms=(time.perf_counter() - t0) * 1000.0,
        )

    tot_wf_execs = 0
    tot_steps = 0
    tot_saves = 0
    tot_restores = 0

    if config_name == "B1":
        n_runs = min(len(inputs), budget)
        for idx, inp in enumerate(inputs[:n_runs]):
            res = check_b1_end_to_end(
                workflow_id=workflow_id,
                input_data=inp,
                clock_seed=seed + idx,
                mutant_backend_factory=backend_factory,
                mutant_session_factory=session_factory,
                norm_level=norm_level,
            )
            tot_wf_execs += res.workflow_executions
            tot_steps += res.executed_steps
            tot_saves += res.save_ops
            tot_restores += res.restore_ops
            if res.killed:
                elapsed_ms = (time.perf_counter() - t0) * 1000.0
                return EvalOutcome(
                    config="B1",
                    strategy="none",
                    workflow_id=workflow_id,
                    killed=1,
                    runs_executed=idx + 1,
                    runs_to_kill=idx + 1,
                    mr_violated=res.mr_violated,
                    diff_fields=res.diff_fields,
                    schedule_id=f"b1_{workflow_id}_in{idx}",
                    cut_k="none",
                    cut_class="none",
                    n_interrupts=0,
                    elapsed_ms=elapsed_ms,
                    workflow_executions=tot_wf_execs,
                    executed_steps=tot_steps,
                    save_ops=tot_saves,
                    restore_ops=tot_restores,
                    save_restore_ops=tot_saves + tot_restores,
                )
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        return EvalOutcome(
            config="B1",
            strategy="none",
            workflow_id=workflow_id,
            killed=0,
            runs_executed=n_runs,
            runs_to_kill=0,
            mr_violated="",
            diff_fields=[],
            schedule_id=f"b1_{workflow_id}_exhausted",
            cut_k="none",
            cut_class="none",
            n_interrupts=0,
            elapsed_ms=elapsed_ms,
            workflow_executions=tot_wf_execs,
            executed_steps=tot_steps,
            save_ops=tot_saves,
            restore_ops=tot_restores,
            save_restore_ops=tot_saves + tot_restores,
        )

    if config_name == "B2":
        schedules = generate_s1_schedules(
            workflow_id=workflow_id,
            inputs=inputs,
            budget=budget,
            seed=seed,
            active_mrs=("B2",),
        )
        for run_idx, sched in enumerate(schedules, start=1):
            res = check_b2_dld_style(
                workflow_id=workflow_id,
                input_data=sched.input_data,
                cut_k=sched.cut_chain[0],
                clock_seed=sched.clock_seed,
                backend_factory=backend_factory,
                session_factory=session_factory,
                norm_level=norm_level,
            )
            tot_wf_execs += res.workflow_executions
            tot_steps += res.executed_steps
            tot_saves += res.save_ops
            tot_restores += res.restore_ops
            if res.killed:
                elapsed_ms = (time.perf_counter() - t0) * 1000.0
                return EvalOutcome(
                    config="B2",
                    strategy="S1",
                    workflow_id=workflow_id,
                    killed=1,
                    runs_executed=run_idx,
                    runs_to_kill=run_idx,
                    mr_violated=res.mr_violated,
                    diff_fields=res.diff_fields,
                    schedule_id=sched.schedule_id,
                    cut_k=",".join(str(k) for k in sched.cut_chain),
                    cut_class=sched.cut_class,
                    n_interrupts=sched.n_interrupts,
                    elapsed_ms=elapsed_ms,
                    workflow_executions=tot_wf_execs,
                    executed_steps=tot_steps,
                    save_ops=tot_saves,
                    restore_ops=tot_restores,
                    save_restore_ops=tot_saves + tot_restores,
                )
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        return EvalOutcome(
            config="B2",
            strategy="S1",
            workflow_id=workflow_id,
            killed=0,
            runs_executed=len(schedules),
            runs_to_kill=0,
            mr_violated="",
            diff_fields=[],
            schedule_id=f"s1_{workflow_id}_b2_exhausted",
            cut_k=",".join(str(k) for k in schedules[-1].cut_chain) if schedules else "",
            cut_class=schedules[-1].cut_class if schedules else "",
            n_interrupts=2,
            elapsed_ms=elapsed_ms,
            workflow_executions=tot_wf_execs,
            executed_steps=tot_steps,
            save_ops=tot_saves,
            restore_ops=tot_restores,
            save_restore_ops=tot_saves + tot_restores,
        )

    if config_name == "B5":
        schedules = generate_b5_schedules(
            workflow_id=workflow_id,
            inputs=inputs,
            budget=budget,
            seed=seed,
        )
        for run_idx, sched in enumerate(schedules, start=1):
            res = check_b5_interrupted_e2e_ref(
                workflow_id=workflow_id,
                input_data=sched.input_data,
                cut_chain=list(sched.cut_chain),
                clock_seed=sched.clock_seed,
                backend_factory=backend_factory,
                session_factory=session_factory,
                norm_level=norm_level,
            )
            tot_wf_execs += res.workflow_executions
            tot_steps += res.executed_steps
            tot_saves += res.save_ops
            tot_restores += res.restore_ops
            if res.killed:
                elapsed_ms = (time.perf_counter() - t0) * 1000.0
                return EvalOutcome(
                    config="B5",
                    strategy="S2",
                    workflow_id=workflow_id,
                    killed=1,
                    runs_executed=run_idx,
                    runs_to_kill=run_idx,
                    mr_violated=res.mr_violated,
                    diff_fields=res.diff_fields,
                    schedule_id=sched.schedule_id,
                    cut_k=",".join(str(k) for k in sched.cut_chain),
                    cut_class=sched.cut_class,
                    n_interrupts=sched.n_interrupts,
                    elapsed_ms=elapsed_ms,
                    workflow_executions=tot_wf_execs,
                    executed_steps=tot_steps,
                    save_ops=tot_saves,
                    restore_ops=tot_restores,
                    save_restore_ops=tot_saves + tot_restores,
                )
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        return EvalOutcome(
            config="B5",
            strategy="S2",
            workflow_id=workflow_id,
            killed=0,
            runs_executed=len(schedules),
            runs_to_kill=0,
            mr_violated="",
            diff_fields=[],
            schedule_id=f"b5_{workflow_id}_exhausted",
            cut_k=",".join(str(k) for k in schedules[-1].cut_chain) if schedules else "",
            cut_class=schedules[-1].cut_class if schedules else "",
            n_interrupts=schedules[-1].n_interrupts if schedules else 0,
            elapsed_ms=elapsed_ms,
            workflow_executions=tot_wf_execs,
            executed_steps=tot_steps,
            save_ops=tot_saves,
            restore_ops=tot_restores,
            save_restore_ops=tot_saves + tot_restores,
        )

    if config_name in CONFIG_ACTIVE_MRS:
        active_mrs = CONFIG_ACTIVE_MRS[config_name]
        schedules = generate_s1_schedules(
            workflow_id=workflow_id,
            inputs=inputs,
            budget=budget,
            seed=seed,
            active_mrs=active_mrs,
        )
        for run_idx, sched in enumerate(schedules, start=1):
            res = execute_mr_schedule(
                sched,
                backend_factory=backend_factory,
                session_factory=session_factory,
                norm_level=norm_level,
            )
            tot_wf_execs += res.workflow_executions
            tot_steps += res.executed_steps
            tot_saves += res.save_ops
            tot_restores += res.restore_ops
            if res.killed:
                elapsed_ms = (time.perf_counter() - t0) * 1000.0
                return EvalOutcome(
                    config=config_name,
                    strategy="S1",
                    workflow_id=workflow_id,
                    killed=1,
                    runs_executed=run_idx,
                    runs_to_kill=run_idx,
                    mr_violated=res.mr_violated,
                    diff_fields=res.diff_fields,
                    schedule_id=sched.schedule_id,
                    cut_k=",".join(str(k) for k in sched.cut_chain),
                    cut_class=sched.cut_class,
                    n_interrupts=sched.n_interrupts,
                    elapsed_ms=elapsed_ms,
                    workflow_executions=tot_wf_execs,
                    executed_steps=tot_steps,
                    save_ops=tot_saves,
                    restore_ops=tot_restores,
                    save_restore_ops=tot_saves + tot_restores,
                )
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        return EvalOutcome(
            config=config_name,
            strategy="S1",
            workflow_id=workflow_id,
            killed=0,
            runs_executed=len(schedules),
            runs_to_kill=0,
            mr_violated="",
            diff_fields=[],
            schedule_id=f"s1_{workflow_id}_{config_name.lower()}_exhausted",
            cut_k=",".join(str(k) for k in schedules[-1].cut_chain) if schedules else "",
            cut_class=schedules[-1].cut_class if schedules else "",
            n_interrupts=schedules[-1].n_interrupts if schedules else 0,
            elapsed_ms=elapsed_ms,
            workflow_executions=tot_wf_execs,
            executed_steps=tot_steps,
            save_ops=tot_saves,
            restore_ops=tot_restores,
            save_restore_ops=tot_saves + tot_restores,
        )

    raise ValueError(f"Unsupported evaluation config: {config_name!r}")
