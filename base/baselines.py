"""Baseline comparators (B1 end-to-end, B2 DLD-style, B4 single-MR) and MR suite runner."""

from __future__ import annotations

from dataclasses import dataclass
import time
from typing import Any

from gen.cuts import execute_prefix_steps
from gen.schedules import InterruptionSchedule, generate_s1_schedules
from mr.normalize import diff_normalized_obs, normalize_obs
from mr.relations import (
    BackendFactory,
    CheckResult,
    SessionFactory,
    _close_backend,
    _make_clock,
    _resolve_factories,
    check_mr1,
    check_mr2,
    check_mr3,
    check_mr4,
    check_mr5,
    run_continuous,
)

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
    """B1: Uninterrupted end-to-end execution compared against golden reference model."""
    obs_gold, _ = run_continuous(
        workflow_id,
        input_data,
        clock_seed=clock_seed,
    )
    obs_target, _ = run_continuous(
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
        )
    return CheckResult(
        killed=0,
        mr_violated="",
        diff_fields=[],
        bk_bytes=0,
        save_all_bytes=0,
        details="B1 passed",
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
        execute_prefix_steps(s0, input_data, cut_k)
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
            )
        return CheckResult(
            killed=0,
            mr_violated="",
            diff_fields=[],
            bk_bytes=0,
            save_all_bytes=0,
            details=f"B2 passed at cut_k={cut_k}",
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
    if config_name not in ("B1", "B2") and config_name not in CONFIG_ACTIVE_MRS:
        raise ValueError(f"Unsupported evaluation config: {config_name!r}")
    if budget < 0:
        raise ValueError(f"budget must be >= 0, got {budget!r}")

    t0 = time.perf_counter()

    if budget == 0 or not inputs:
        return EvalOutcome(
            config=config_name,
            strategy="none" if config_name == "B1" else "S1",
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
        )

    raise ValueError(f"Unsupported evaluation config: {config_name!r}")
