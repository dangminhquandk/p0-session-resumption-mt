"""Experiment E3 (RQ3): Cut-point selection strategy (S1 stratified vs. S2 / B3 random cut)."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
import statistics
import time
from typing import Any, Sequence

import yaml

from base.baselines import execute_mr_schedule
from exp.plots import plot_e3_kill_curve
from exp.schema import RunRecord, rewrite_runs_csv_for_exp
from exp.stats import (
    exact_mcnemar_test,
    holm_step_down,
    paired_diff_bootstrap_ci,
    paired_proportion_diff_ci,
    vargha_delaney_a12,
    wilcoxon_paired,
)
from gen.cuts import validate_cuts_against_config
from gen.inputs import generate_inputs
from gen.schedules import (
    InterruptionSchedule,
    generate_s1_schedules,
    generate_s2_controlled_schedules,
    generate_s2_schedules,
)
from mut.filter import screen_all_mutants

E3_STRATEGIES: tuple[tuple[str, str], ...] = (
    ("S1", "MR"),
    ("S2", "B3"),
)

E3_CTRL_STRATEGIES: tuple[tuple[str, str], ...] = (
    ("S1", "MR"),
    ("S2_ctrl", "B3_ctrl"),
)

E3_COST_COLUMNS: tuple[str, ...] = (
    "strategy",
    "config_label",
    "n_mutants",
    "n_seeds",
    "total_test_checks",
    "total_workflow_executions",
    "total_executed_steps",
    "total_save_ops",
    "total_restore_ops",
    "total_save_restore_ops",
    "total_elapsed_ms",
    "mean_checks_per_mutant_seed",
    "mean_wf_execs_per_check",
    "mean_steps_per_check",
    "mean_save_restore_per_check",
    "mean_rtk_censored",
)

E3_BY_MUTANT_COLUMNS: tuple[str, ...] = (
    "mutant_id",
    "operator_id",
    "workflow",
    "fault_class",
    "strategy",
    "kr_10",
    "kr_25",
    "kr_50",
    "kr_100",
    "kr_300",
    "auc_norm",
    "median_runs_to_kill",
    "mean_runs_to_kill",
    "min_runs_to_kill",
    "max_runs_to_kill",
)

E3_SUMMARY_COLUMNS: tuple[str, ...] = (
    "strategy",
    "config_label",
    "n_mutants",
    "n_seeds",
    "budget",
    "kr_10",
    "kr_25",
    "kr_50",
    "kr_100",
    "kr_300",
    "auc_norm",
    "median_mutant_rtk",
    "mean_mutant_rtk",
    "pooled_median_rtk",
)

E3_SENS_BY_SEED_COLUMNS: tuple[str, ...] = (
    "seed",
    "strategy",
    "config_label",
    "n_mutants",
    "kr_10",
    "kr_25",
    "kr_50",
    "kr_100",
    "kr_300",
    "auc_norm",
    "median_rtk",
    "mean_rtk",
)

E3_SENS_SUMMARY_COLUMNS: tuple[str, ...] = (
    "strategy",
    "config_label",
    "n_mutants",
    "n_seeds",
    "budget",
    "kr_10",
    "kr_25",
    "kr_50",
    "kr_100",
    "kr_300",
    "auc_norm",
    "seed_auc_std",
    "seed_auc_min",
    "seed_auc_max",
    "seed_auc_iqr",
    "median_mutant_rtk",
    "mean_mutant_rtk",
    "pooled_median_rtk",
    "seed_auc_wins",
    "seed_auc_ties",
    "seed_auc_losses",
)

E3_STATS_COLUMNS: tuple[str, ...] = (
    "comparison",
    "metric",
    "n_mutants",
    "s1_mean",
    "s2_mean",
    "s1_median",
    "s2_median",
    "diff_mean",
    "ci_low",
    "ci_high",
    "mcnemar_b",
    "mcnemar_c",
    "mcnemar_p",
    "wilcoxon_stat",
    "p_value",
    "p_value_holm",
    "a12",
    "threshold_a12",
    "trend_threshold_a12",
    "meets_a12_threshold",
    "meets_trend_threshold",
    "significant_005",
)


def _load_config(config_path: Path) -> dict[str, Any]:
    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")
    with config_path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle)
    if not isinstance(data, dict):
        raise ValueError(f"Invalid YAML structure in {config_path}")
    return data


def _write_csv(path: Path, columns: tuple[str, ...], rows: list[list[Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(columns)
        writer.writerows(rows)


def compute_normalized_auc(
    kill_rates: Sequence[float],
    checkpoints: Sequence[int],
    budget: int,
) -> float:
    """Compute normalized trapezoidal AUC in [0, 1] anchored at (0, 0.0) up to ``budget``."""
    if len(kill_rates) == 0 or len(kill_rates) != len(checkpoints):
        raise ValueError("kill_rates and checkpoints must be non-empty and equal length")
    if budget <= 0 or int(checkpoints[-1]) != budget:
        raise ValueError(f"Final checkpoint must equal positive budget={budget}, got {checkpoints!r}")

    xs = [0, *[int(c) for c in checkpoints]]
    ys = [0.0, *[float(v) for v in kill_rates]]
    for idx in range(len(xs) - 1):
        if xs[idx + 1] <= xs[idx]:
            raise ValueError(f"checkpoints must be strictly increasing: {checkpoints!r}")
        if not (0.0 <= ys[idx + 1] <= 1.0):
            raise ValueError(f"kill_rate must be in [0, 1], got {ys[idx + 1]!r}")

    area = sum(0.5 * (ys[i] + ys[i + 1]) * (xs[i + 1] - xs[i]) for i in range(len(xs) - 1))
    auc = area / float(budget)
    if not (0.0 <= auc <= 1.0):
        raise AssertionError(f"AUC out of [0, 1]: {auc}")
    return auc


def _run_schedules_until_kill_with_cost(
    schedules: Sequence[InterruptionSchedule],
    config_label: str,
    strategy: str,
    workflow_id: str,
    mutant_id: str,
    seed: int,
    norm_level: str,
    noise_level: str,
    backend_factory: Any = None,
    session_factory: Any = None,
) -> tuple[int, int, RunRecord, dict[str, float]]:
    """Execute ``schedules`` sequentially until first kill, returning cost metrics too."""
    t0 = time.perf_counter()
    tot_wf = 0
    tot_steps = 0
    tot_saves = 0
    tot_restores = 0
    if not schedules:
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        rec = RunRecord(
            exp="E3",
            workflow=workflow_id,
            mutant_id=mutant_id,
            config=config_label,
            strategy=strategy,
            seed=seed,
            schedule_id=f"{strategy.lower()}_{workflow_id}_sd{seed}_empty",
            cut_k="none",
            cut_class="none",
            n_interrupts=0,
            killed=0,
            mr_violated="",
            diff_fields="",
            runs_to_kill=0,
            time_ms=elapsed_ms,
            norm_level=norm_level,
            noise_level=noise_level,
        )
        return 0, 0, rec, {
            "test_checks": 0.0,
            "workflow_executions": 0.0,
            "executed_steps": 0.0,
            "save_ops": 0.0,
            "restore_ops": 0.0,
            "elapsed_ms": elapsed_ms,
        }

    for run_idx, sched in enumerate(schedules, start=1):
        res = execute_mr_schedule(
            sched,
            backend_factory=backend_factory,
            session_factory=session_factory,
            norm_level=norm_level,
        )
        tot_wf += res.workflow_executions
        tot_steps += res.executed_steps
        tot_saves += res.save_ops
        tot_restores += res.restore_ops
        if res.killed:
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            rec = RunRecord(
                exp="E3",
                workflow=workflow_id,
                mutant_id=mutant_id,
                config=config_label,
                strategy=strategy,
                seed=seed,
                schedule_id=sched.schedule_id,
                cut_k=",".join(str(k) for k in sched.cut_chain),
                cut_class=sched.cut_class,
                n_interrupts=sched.n_interrupts,
                killed=1,
                mr_violated=res.mr_violated,
                diff_fields=";".join(res.diff_fields),
                runs_to_kill=run_idx,
                time_ms=elapsed_ms,
                norm_level=norm_level,
                noise_level=noise_level,
            )
            return 1, run_idx, rec, {
                "test_checks": float(run_idx),
                "workflow_executions": float(tot_wf),
                "executed_steps": float(tot_steps),
                "save_ops": float(tot_saves),
                "restore_ops": float(tot_restores),
                "elapsed_ms": elapsed_ms,
            }

    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    last_sched = schedules[-1]
    rec = RunRecord(
        exp="E3",
        workflow=workflow_id,
        mutant_id=mutant_id,
        config=config_label,
        strategy=strategy,
        seed=seed,
        schedule_id=f"{strategy.lower()}_{workflow_id}_sd{seed}_exhausted",
        cut_k=",".join(str(k) for k in last_sched.cut_chain),
        cut_class=last_sched.cut_class,
        n_interrupts=last_sched.n_interrupts,
        killed=0,
        mr_violated="",
        diff_fields="",
        runs_to_kill=0,
        time_ms=elapsed_ms,
        norm_level=norm_level,
        noise_level=noise_level,
    )
    return 0, 0, rec, {
        "test_checks": float(len(schedules)),
        "workflow_executions": float(tot_wf),
        "executed_steps": float(tot_steps),
        "save_ops": float(tot_saves),
        "restore_ops": float(tot_restores),
        "elapsed_ms": elapsed_ms,
    }


def _run_schedules_until_kill(
    schedules: Sequence[InterruptionSchedule],
    config_label: str,
    strategy: str,
    workflow_id: str,
    mutant_id: str,
    seed: int,
    norm_level: str,
    noise_level: str,
    backend_factory: Any = None,
    session_factory: Any = None,
) -> tuple[int, int, RunRecord]:
    k, rtk, rec, _ = _run_schedules_until_kill_with_cost(
        schedules=schedules,
        config_label=config_label,
        strategy=strategy,
        workflow_id=workflow_id,
        mutant_id=mutant_id,
        seed=seed,
        norm_level=norm_level,
        noise_level=noise_level,
        backend_factory=backend_factory,
        session_factory=session_factory,
    )
    return k, rtk, rec


def _aggregate_by_mutant_and_summary(
    valid_mutants: Sequence[Any],
    outcomes: dict[str, dict[str, list[tuple[int, int]]]],
    checkpoints: Sequence[int],
    n_seeds: int,
    budget: int,
    strategies: Sequence[tuple[str, str]] = E3_STRATEGIES,
) -> tuple[list[dict[str, Any]], dict[tuple[str, str], dict[str, Any]], list[dict[str, Any]], dict[str, list[list[float]]]]:
    """Aggregate per-mutant curves, overall summary rows, and per-seed curves for a seed set."""
    by_mutant_rows: list[dict[str, Any]] = []
    by_mutant_lookup: dict[tuple[str, str], dict[str, Any]] = {}
    for spec in valid_mutants:
        mid = spec.mutant_id
        for strat, _ in strategies:
            seed_pairs = outcomes[strat][mid]
            cp_rates_raw: list[float] = []
            for cp in checkpoints:
                rate = sum(1.0 for k, r in seed_pairs if k == 1 and 1 <= r <= cp) / float(n_seeds)
                cp_rates_raw.append(rate)

            for idx in range(len(cp_rates_raw) - 1):
                if cp_rates_raw[idx] > cp_rates_raw[idx + 1]:
                    raise AssertionError(
                        f"Non-monotonic kill curve for {mid} ({strat}): {cp_rates_raw}"
                    )

            auc_raw = compute_normalized_auc(cp_rates_raw, checkpoints, budget)
            censored_rtks = [r if k == 1 else budget + 1 for k, r in seed_pairs]
            mean_rtk_raw = float(statistics.mean(censored_rtks))

            row = {
                "mutant_id": mid,
                "operator_id": spec.operator_id,
                "workflow": spec.workflow,
                "fault_class": spec.fault_class,
                "strategy": strat,
                "kr_10": round(cp_rates_raw[0], 4),
                "kr_25": round(cp_rates_raw[1], 4),
                "kr_50": round(cp_rates_raw[2], 4),
                "kr_100": round(cp_rates_raw[3], 4),
                "kr_300": round(cp_rates_raw[4], 4),
                "auc_norm": round(auc_raw, 6),
                "median_runs_to_kill": round(float(statistics.median(censored_rtks)), 2),
                "mean_runs_to_kill": round(mean_rtk_raw, 2),
                "min_runs_to_kill": int(min(censored_rtks)),
                "max_runs_to_kill": int(max(censored_rtks)),
                "_kr_raw": dict(zip(checkpoints, cp_rates_raw)),
                "_auc_raw": auc_raw,
                "_mean_rtk_raw": mean_rtk_raw,
            }
            by_mutant_rows.append(row)
            by_mutant_lookup[(strat, mid)] = row

    summary_rows: list[dict[str, Any]] = []
    seed_curves: dict[str, list[list[float]]] = {}
    n_valid = len(valid_mutants)

    for strat, cfg_label in strategies:
        strat_rows = [by_mutant_lookup[(strat, m.mutant_id)] for m in valid_mutants]
        mean_cp_rates_raw = [
            float(statistics.mean(r["_kr_raw"][cp] for r in strat_rows))
            for cp in checkpoints
        ]
        for idx in range(len(mean_cp_rates_raw) - 1):
            if mean_cp_rates_raw[idx] > mean_cp_rates_raw[idx + 1]:
                raise AssertionError(f"Non-monotonic aggregate curve for {strat}: {mean_cp_rates_raw}")

        auc_agg = round(compute_normalized_auc(mean_cp_rates_raw, checkpoints, budget), 4)
        pooled_rtks = [
            (r if k == 1 else budget + 1)
            for m in valid_mutants
            for k, r in outcomes[strat][m.mutant_id]
        ]

        summary_rows.append(
            {
                "strategy": strat,
                "config_label": cfg_label,
                "n_mutants": n_valid,
                "n_seeds": n_seeds,
                "budget": budget,
                "kr_10": round(mean_cp_rates_raw[0], 4),
                "kr_25": round(mean_cp_rates_raw[1], 4),
                "kr_50": round(mean_cp_rates_raw[2], 4),
                "kr_100": round(mean_cp_rates_raw[3], 4),
                "kr_300": round(mean_cp_rates_raw[4], 4),
                "auc_norm": auc_agg,
                "median_mutant_rtk": round(float(statistics.median(r["median_runs_to_kill"] for r in strat_rows)), 2),
                "mean_mutant_rtk": round(float(statistics.mean(pooled_rtks)), 2),
                "pooled_median_rtk": round(float(statistics.median(pooled_rtks)), 2),
            }
        )

        per_seed_list: list[list[float]] = []
        for s_idx in range(n_seeds):
            curve = [
                sum(
                    1.0
                    for m in valid_mutants
                    if outcomes[strat][m.mutant_id][s_idx][0] == 1
                    and 1 <= outcomes[strat][m.mutant_id][s_idx][1] <= cp
                )
                / float(n_valid)
                for cp in checkpoints
            ]
            per_seed_list.append(curve)
        seed_curves[strat] = per_seed_list

    return by_mutant_rows, by_mutant_lookup, summary_rows, seed_curves


def _format_p(p: float) -> float:
    return round(p, 8) if (p == 0.0 or p >= 1e-6) else float(f"{p:.6e}")


def _compute_e3_stats(
    valid_mutants: Sequence[Any],
    by_mutant_lookup: dict[tuple[str, str], dict[str, Any]],
    a12_threshold: float,
    a12_trend_threshold: float,
    s1_key: str = "S1",
    s2_key: str = "S2",
    comparison_label: str = "S1 vs S2",
    include_checkpoints: bool = False,
    boot_seed: int = 20261207,
) -> list[dict[str, Any]]:
    """Compute paired Wilcoxon, A12, paired bootstrap 95% CI, and Holm-adjusted p-values."""
    n_valid = len(valid_mutants)
    metrics: list[tuple[str, list[float], list[float], bool]] = []
    if include_checkpoints:
        for cp in (10, 25, 50, 100):
            metrics.append(
                (
                    f"kill_rate_{cp}",
                    [float(by_mutant_lookup[(s1_key, m.mutant_id)]["_kr_raw"][cp]) for m in valid_mutants],
                    [float(by_mutant_lookup[(s2_key, m.mutant_id)]["_kr_raw"][cp]) for m in valid_mutants],
                    False,
                )
            )
    metrics.extend(
        [
            (
                "kill_rate_300",
                [float(by_mutant_lookup[(s1_key, m.mutant_id)]["_kr_raw"][300]) for m in valid_mutants],
                [float(by_mutant_lookup[(s2_key, m.mutant_id)]["_kr_raw"][300]) for m in valid_mutants],
                True,
            ),
            (
                "auc_norm",
                [float(by_mutant_lookup[(s1_key, m.mutant_id)]["_auc_raw"]) for m in valid_mutants],
                [float(by_mutant_lookup[(s2_key, m.mutant_id)]["_auc_raw"]) for m in valid_mutants],
                True,
            ),
        ]
    )
    if include_checkpoints:
        metrics.append(
            (
                "mean_rtk",
                [float(by_mutant_lookup[(s1_key, m.mutant_id)]["_mean_rtk_raw"]) for m in valid_mutants],
                [float(by_mutant_lookup[(s2_key, m.mutant_id)]["_mean_rtk_raw"]) for m in valid_mutants],
                False,
            )
        )

    raw_stats: list[dict[str, Any]] = []
    primary_indices: list[int] = []
    primary_pvals: list[float] = []
    cp_indices: list[int] = []
    cp_pvals: list[float] = []

    for idx, (metric_name, v1, v2, is_primary) in enumerate(metrics):
        w_stat, p_val = wilcoxon_paired(v1, v2, alternative="two-sided")
        a12 = vargha_delaney_a12(v1, v2)
        is_binary = all(v in (0.0, 1.0) for v in v1) and all(v in (0.0, 1.0) for v in v2)
        if is_binary:
            diff_m, ci_lo, ci_hi = paired_proportion_diff_ci(v1, v2, confidence=0.95)
            mc_b, mc_c, mc_p = exact_mcnemar_test(v1, v2, alternative="two-sided")
            mc_b_s: Any = mc_b
            mc_c_s: Any = mc_c
            mc_p_s: Any = _format_p(mc_p)
        else:
            diff_m, ci_lo, ci_hi = paired_diff_bootstrap_ci(
                v1,
                v2,
                confidence=0.95,
                n_boot=5000,
                seed=boot_seed + idx * 13,
            )
            mc_b_s, mc_c_s, mc_p_s = "", "", ""

        raw_stats.append(
            {
                "comparison": comparison_label,
                "metric": metric_name,
                "n_mutants": n_valid,
                "s1_mean": round(float(statistics.mean(v1)), 4),
                "s2_mean": round(float(statistics.mean(v2)), 4),
                "s1_median": round(float(statistics.median(v1)), 4),
                "s2_median": round(float(statistics.median(v2)), 4),
                "diff_mean": round(diff_m, 4),
                "ci_low": round(ci_lo, 4),
                "ci_high": round(ci_hi, 4),
                "mcnemar_b": mc_b_s,
                "mcnemar_c": mc_c_s,
                "mcnemar_p": mc_p_s,
                "wilcoxon_stat": round(w_stat, 4),
                "p_value": _format_p(p_val),
                "a12": round(a12, 4),
                "threshold_a12": a12_threshold,
                "trend_threshold_a12": a12_trend_threshold,
                "meets_a12_threshold": int(a12 >= a12_threshold),
                "meets_trend_threshold": int(a12 >= a12_trend_threshold),
            }
        )
        if is_primary:
            primary_indices.append(idx)
            primary_pvals.append(p_val)
        else:
            cp_indices.append(idx)
            cp_pvals.append(p_val)

    for idx, p_adj in zip(primary_indices, holm_step_down(primary_pvals)):
        raw_stats[idx]["p_value_holm"] = _format_p(p_adj)
        raw_stats[idx]["significant_005"] = int(p_adj < 0.05)
    if cp_indices:
        for idx, p_adj in zip(cp_indices, holm_step_down(cp_pvals)):
            raw_stats[idx]["p_value_holm"] = _format_p(p_adj)
            raw_stats[idx]["significant_005"] = int(p_adj < 0.05)
    return raw_stats


def _run_e3_sensitivity(
    valid_mutants: Sequence[Any],
    inputs_by_wf: dict[str, list[dict[str, Any]]],
    cached_by_seed: dict[tuple[str, int, str], tuple[int, int]],
    sens_seeds: Sequence[int],
    checkpoints: Sequence[int],
    budget: int,
    norm_level: str,
    noise_level: str,
    a12_threshold: float,
    a12_trend_threshold: float,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    """Run multi-seed sensitivity (e.g. 30 seeds) reusing cached frozen seeds."""
    sens_outcomes: dict[str, dict[str, list[tuple[int, int]]]] = {
        strat: {m.mutant_id: [] for m in valid_mutants}
        for strat, _ in E3_STRATEGIES
    }
    by_seed_rows: list[dict[str, Any]] = []
    seed_aucs_by_strat: dict[str, list[float]] = {strat: [] for strat, _ in E3_STRATEGIES}
    n_valid = len(valid_mutants)

    for seed in sens_seeds:
        scheds_cache: dict[str, dict[str, list[InterruptionSchedule]]] | None = None
        for strat, cfg_label in E3_STRATEGIES:
            seed_pairs: list[tuple[int, int]] = []
            for spec in valid_mutants:
                cache_key = (strat, seed, spec.mutant_id)
                if cache_key in cached_by_seed:
                    k_res, rtk_res = cached_by_seed[cache_key]
                else:
                    if scheds_cache is None:
                        scheds_cache = {
                            "S1": {
                                wf: generate_s1_schedules(wf, inputs_by_wf[wf], budget=budget, seed=seed)
                                for wf in ("A", "B")
                            },
                            "S2": {
                                wf: generate_s2_schedules(wf, inputs_by_wf[wf], budget=budget, seed=seed)
                                for wf in ("A", "B")
                            },
                        }
                    bf, sf = spec.make_factories()
                    k_res, rtk_res, _ = _run_schedules_until_kill(
                        schedules=scheds_cache[strat][spec.workflow],
                        config_label=cfg_label,
                        strategy=strat,
                        workflow_id=spec.workflow,
                        mutant_id=spec.mutant_id,
                        seed=seed,
                        norm_level=norm_level,
                        noise_level=noise_level,
                        backend_factory=bf,
                        session_factory=sf,
                    )
                sens_outcomes[strat][spec.mutant_id].append((k_res, rtk_res))
                seed_pairs.append((k_res, rtk_res))

            cp_rates_raw = [
                sum(1.0 for k, r in seed_pairs if k == 1 and 1 <= r <= cp) / float(n_valid)
                for cp in checkpoints
            ]
            auc_seed = round(compute_normalized_auc(cp_rates_raw, checkpoints, budget), 6)
            cp_rates = [round(r, 4) for r in cp_rates_raw]
            seed_aucs_by_strat[strat].append(auc_seed)
            censored = [r if k == 1 else budget + 1 for k, r in seed_pairs]
            by_seed_rows.append(
                {
                    "seed": seed,
                    "strategy": strat,
                    "config_label": cfg_label,
                    "n_mutants": n_valid,
                    "kr_10": cp_rates[0],
                    "kr_25": cp_rates[1],
                    "kr_50": cp_rates[2],
                    "kr_100": cp_rates[3],
                    "kr_300": cp_rates[4],
                    "auc_norm": auc_seed,
                    "median_rtk": round(float(statistics.median(censored)), 2),
                    "mean_rtk": round(float(statistics.mean(censored)), 2),
                }
            )

    sens_by_mutant, sens_lookup, base_summary, _ = _aggregate_by_mutant_and_summary(
        valid_mutants=valid_mutants,
        outcomes=sens_outcomes,
        checkpoints=checkpoints,
        n_seeds=len(sens_seeds),
        budget=budget,
    )
    sens_stats = _compute_e3_stats(
        valid_mutants=valid_mutants,
        by_mutant_lookup=sens_lookup,
        a12_threshold=a12_threshold,
        a12_trend_threshold=a12_trend_threshold,
    )

    s1_aucs = seed_aucs_by_strat["S1"]
    s2_aucs = seed_aucs_by_strat["S2"]
    s1_wins = sum(1 for a, b in zip(s1_aucs, s2_aucs) if a > b)
    ties = sum(1 for a, b in zip(s1_aucs, s2_aucs) if a == b)
    s1_losses = sum(1 for a, b in zip(s1_aucs, s2_aucs) if a < b)

    sens_summary: list[dict[str, Any]] = []
    for row in base_summary:
        strat = row["strategy"]
        aucs = seed_aucs_by_strat[strat]
        if len(aucs) >= 4:
            quants = statistics.quantiles(aucs, n=4, method="inclusive")
            iqr_val = quants[2] - quants[0]
        else:
            iqr_val = max(aucs) - min(aucs)
        wins, losses = (s1_wins, s1_losses) if strat == "S1" else (s1_losses, s1_wins)
        sens_summary.append(
            {
                **row,
                "seed_auc_std": round(float(statistics.stdev(aucs)), 6) if len(aucs) > 1 else 0.0,
                "seed_auc_min": round(float(min(aucs)), 6),
                "seed_auc_max": round(float(max(aucs)), 6),
                "seed_auc_iqr": round(float(iqr_val), 6),
                "seed_auc_wins": wins,
                "seed_auc_ties": ties,
                "seed_auc_losses": losses,
            }
        )

    return sens_summary, sens_by_mutant, by_seed_rows, sens_stats


def run_e3(
    config_path: Path,
    runs_out_path: Path,
    tables_dir: Path,
    figs_dir: Path,
) -> dict[str, Any]:
    """Execute Experiment E3 (RQ3: S1 vs. S2/B3) over 5 seeds x 300 runs/mutant."""
    cfg = _load_config(config_path)
    validate_cuts_against_config(cfg)

    base_seed = int(cfg["base_seed"])
    budget = int(cfg.get("e3_budget_per_mutant", 300))
    checkpoints = [int(c) for c in cfg.get("e3_checkpoints", [10, 25, 50, 100, 300])]
    if checkpoints != [10, 25, 50, 100, 300]:
        raise ValueError(f"Expected checkpoints [10, 25, 50, 100, 300], got {checkpoints!r}")
    seeds = [int(s) for s in cfg.get("e3_seeds", [101, 202, 303, 404, 505])]
    norm_level = str(cfg.get("default_norm_level", "N3"))
    noise_level = str(cfg.get("default_noise_level", "Z0"))
    stats_cfg = cfg.get("statistics", {})
    a12_threshold = float(stats_cfg.get("a12_threshold", 0.64))
    a12_trend_threshold = float(stats_cfg.get("a12_trend_threshold", 0.56))

    n_screen = int(cfg.get("e2_screening_inputs", 50))
    n_eval = int(cfg.get("e2_eval_inputs", 50))
    _, valid_mutants = screen_all_mutants(
        n_inputs=n_screen,
        base_seed=base_seed,
        norm_level=norm_level,
    )

    inputs_by_wf = {
        "A": generate_inputs("A", n_eval, seed=base_seed + 2100),
        "B": generate_inputs("B", n_eval, seed=base_seed + 2200),
    }

    e3_records: list[RunRecord] = []

    # Golden sanity check for S2 (B3) on A and B (0 false alarms required)
    for wf in ("A", "B"):
        s2_gold_scheds = generate_s2_schedules(wf, inputs_by_wf[wf], budget=budget, seed=seeds[0])
        killed_g, _, rec_g = _run_schedules_until_kill(
            schedules=s2_gold_scheds,
            config_label="B3",
            strategy="S2",
            workflow_id=wf,
            mutant_id="",
            seed=seeds[0],
            norm_level=norm_level,
            noise_level=noise_level,
        )
        e3_records.append(rec_g)
        if killed_g != 0:
            raise AssertionError(f"Golden SUT false alarm under S2 (B3) on workflow={wf}: {rec_g}")

    # outcomes[strategy][mutant_id] -> list of (killed, rtk_raw) across the 5 seeds
    outcomes: dict[str, dict[str, list[tuple[int, int]]]] = {
        strat: {m.mutant_id: [] for m in valid_mutants}
        for strat, _ in E3_STRATEGIES
    }
    cached_by_seed: dict[tuple[str, int, str], tuple[int, int]] = {}

    for seed in seeds:
        scheds_by_strat_wf: dict[str, dict[str, list[InterruptionSchedule]]] = {
            "S1": {wf: generate_s1_schedules(wf, inputs_by_wf[wf], budget=budget, seed=seed) for wf in ("A", "B")},
            "S2": {wf: generate_s2_schedules(wf, inputs_by_wf[wf], budget=budget, seed=seed) for wf in ("A", "B")},
        }
        for strat, cfg_label in E3_STRATEGIES:
            for spec in valid_mutants:
                bf, sf = spec.make_factories()
                killed, rtk, rec = _run_schedules_until_kill(
                    schedules=scheds_by_strat_wf[strat][spec.workflow],
                    config_label=cfg_label,
                    strategy=strat,
                    workflow_id=spec.workflow,
                    mutant_id=spec.mutant_id,
                    seed=seed,
                    norm_level=norm_level,
                    noise_level=noise_level,
                    backend_factory=bf,
                    session_factory=sf,
                )
                outcomes[strat][spec.mutant_id].append((killed, rtk))
                cached_by_seed[(strat, seed, spec.mutant_id)] = (killed, rtk)
                e3_records.append(rec)

    by_mutant_rows, by_mutant_lookup, summary_rows, seed_curves = _aggregate_by_mutant_and_summary(
        valid_mutants=valid_mutants,
        outcomes=outcomes,
        checkpoints=checkpoints,
        n_seeds=len(seeds),
        budget=budget,
    )
    stats_rows = _compute_e3_stats(
        valid_mutants=valid_mutants,
        by_mutant_lookup=by_mutant_lookup,
        a12_threshold=a12_threshold,
        a12_trend_threshold=a12_trend_threshold,
    )

    sens_seeds = [int(s) for s in cfg.get("e3_sensitivity_seeds", [101 * i for i in range(1, 31)])]
    sens_summary, sens_by_mutant, sens_by_seed, sens_stats = _run_e3_sensitivity(
        valid_mutants=valid_mutants,
        inputs_by_wf=inputs_by_wf,
        cached_by_seed=cached_by_seed,
        sens_seeds=sens_seeds,
        checkpoints=checkpoints,
        budget=budget,
        norm_level=norm_level,
        noise_level=noise_level,
        a12_threshold=a12_threshold,
        a12_trend_threshold=a12_trend_threshold,
    )

    # Controlled E3 (S1 vs S2_ctrl): exact 1-to-1 matched inputs, MR distribution, n_interrupts, clock_seed
    ctrl_outcomes: dict[str, dict[str, list[tuple[int, int]]]] = {
        strat: {m.mutant_id: [] for m in valid_mutants}
        for strat, _ in E3_CTRL_STRATEGIES
    }
    ctrl_cost_totals: dict[str, dict[str, float]] = {
        strat: {
            "test_checks": 0.0,
            "workflow_executions": 0.0,
            "executed_steps": 0.0,
            "save_ops": 0.0,
            "restore_ops": 0.0,
            "elapsed_ms": 0.0,
        }
        for strat in ("S1", "S2_ctrl", "S2")
    }
    ctrl_rtk_cens: dict[str, list[int]] = {"S1": [], "S2_ctrl": [], "S2": []}
    ctrl_by_seed_rows: list[dict[str, Any]] = []
    ctrl_seed_aucs: dict[str, list[float]] = {strat: [] for strat, _ in E3_CTRL_STRATEGIES}
    n_valid = len(valid_mutants)

    for seed in sens_seeds:
        scheds_ctrl_wf: dict[str, dict[str, list[InterruptionSchedule]]] = {
            "S1": {wf: generate_s1_schedules(wf, inputs_by_wf[wf], budget=budget, seed=seed) for wf in ("A", "B")},
            "S2_ctrl": {wf: generate_s2_controlled_schedules(wf, inputs_by_wf[wf], budget=budget, seed=seed) for wf in ("A", "B")},
            "S2": {wf: generate_s2_schedules(wf, inputs_by_wf[wf], budget=budget, seed=seed) for wf in ("A", "B")},
        }
        for strat, cfg_label in (("S1", "MR"), ("S2_ctrl", "B3_ctrl"), ("S2", "B3")):
            seed_pairs: list[tuple[int, int]] = []
            for spec in valid_mutants:
                bf, sf = spec.make_factories()
                k_res, rtk_res, ctrl_record, cdict = _run_schedules_until_kill_with_cost(
                    schedules=scheds_ctrl_wf[strat][spec.workflow],
                    config_label=cfg_label,
                    strategy=strat,
                    workflow_id=spec.workflow,
                    mutant_id=spec.mutant_id,
                    seed=seed,
                    norm_level=norm_level,
                    noise_level=noise_level,
                    backend_factory=bf,
                    session_factory=sf,
                )
                if strat == "S2_ctrl" or seed not in seeds:
                    e3_records.append(ctrl_record)
                for ck in ctrl_cost_totals[strat]:
                    ctrl_cost_totals[strat][ck] += cdict[ck]
                ctrl_rtk_cens[strat].append(rtk_res if k_res == 1 else (budget + 1))
                if strat in ("S1", "S2_ctrl"):
                    ctrl_outcomes[strat][spec.mutant_id].append((k_res, rtk_res))
                    seed_pairs.append((k_res, rtk_res))

            if strat in ("S1", "S2_ctrl"):
                cp_rates_raw = [
                    sum(1.0 for k, r in seed_pairs if k == 1 and 1 <= r <= cp) / float(n_valid)
                    for cp in checkpoints
                ]
                auc_seed = round(compute_normalized_auc(cp_rates_raw, checkpoints, budget), 6)
                cp_rates = [round(r, 4) for r in cp_rates_raw]
                ctrl_seed_aucs[strat].append(auc_seed)
                censored = [r if k == 1 else budget + 1 for k, r in seed_pairs]
                ctrl_by_seed_rows.append(
                    {
                        "seed": seed,
                        "strategy": strat,
                        "config_label": cfg_label,
                        "n_mutants": n_valid,
                        "kr_10": cp_rates[0],
                        "kr_25": cp_rates[1],
                        "kr_50": cp_rates[2],
                        "kr_100": cp_rates[3],
                        "kr_300": cp_rates[4],
                        "auc_norm": auc_seed,
                        "median_rtk": round(float(statistics.median(censored)), 2),
                        "mean_rtk": round(float(statistics.mean(censored)), 2),
                    }
                )

    # Controlled 5-seed subset (frozen seeds 101..505)
    ctrl_5_outcomes: dict[str, dict[str, list[tuple[int, int]]]] = {
        strat: {m.mutant_id: ctrl_outcomes[strat][m.mutant_id][: len(seeds)] for m in valid_mutants}
        for strat, _ in E3_CTRL_STRATEGIES
    }
    _, ctrl_5_lookup, ctrl_5_summary, ctrl_5_curves = _aggregate_by_mutant_and_summary(
        valid_mutants=valid_mutants,
        outcomes=ctrl_5_outcomes,
        checkpoints=checkpoints,
        n_seeds=len(seeds),
        budget=budget,
        strategies=E3_CTRL_STRATEGIES,
    )
    ctrl_5_stats = _compute_e3_stats(
        valid_mutants=valid_mutants,
        by_mutant_lookup=ctrl_5_lookup,
        a12_threshold=a12_threshold,
        a12_trend_threshold=a12_trend_threshold,
        s1_key="S1",
        s2_key="S2_ctrl",
        comparison_label="S1 vs S2_ctrl (5 seeds)",
        include_checkpoints=True,
        boot_seed=base_seed + 3100,
    )

    # Controlled 30-seed full audit
    ctrl_30_by_mutant, ctrl_30_lookup, ctrl_30_base_summary, _ = _aggregate_by_mutant_and_summary(
        valid_mutants=valid_mutants,
        outcomes=ctrl_outcomes,
        checkpoints=checkpoints,
        n_seeds=len(sens_seeds),
        budget=budget,
        strategies=E3_CTRL_STRATEGIES,
    )
    ctrl_30_stats = _compute_e3_stats(
        valid_mutants=valid_mutants,
        by_mutant_lookup=ctrl_30_lookup,
        a12_threshold=a12_threshold,
        a12_trend_threshold=a12_trend_threshold,
        s1_key="S1",
        s2_key="S2_ctrl",
        comparison_label="S1 vs S2_ctrl (30 seeds)",
        include_checkpoints=True,
        boot_seed=base_seed + 3200,
    )

    s1_c_aucs = ctrl_seed_aucs["S1"]
    s2c_aucs = ctrl_seed_aucs["S2_ctrl"]
    c_wins = sum(1 for a, b in zip(s1_c_aucs, s2c_aucs) if a > b)
    c_ties = sum(1 for a, b in zip(s1_c_aucs, s2c_aucs) if a == b)
    c_losses = sum(1 for a, b in zip(s1_c_aucs, s2c_aucs) if a < b)
    ctrl_30_summary: list[dict[str, Any]] = []
    for row in ctrl_30_base_summary:
        strat = row["strategy"]
        aucs = ctrl_seed_aucs[strat]
        quants = statistics.quantiles(aucs, n=4, method="inclusive")
        wins, losses = (c_wins, c_losses) if strat == "S1" else (c_losses, c_wins)
        ctrl_30_summary.append(
            {
                **row,
                "seed_auc_std": round(float(statistics.stdev(aucs)), 6),
                "seed_auc_min": round(float(min(aucs)), 6),
                "seed_auc_max": round(float(max(aucs)), 6),
                "seed_auc_iqr": round(float(quants[2] - quants[0]), 6),
                "seed_auc_wins": wins,
                "seed_auc_ties": c_ties,
                "seed_auc_losses": losses,
            }
        )

    e3_cost_rows: list[dict[str, Any]] = []
    for strat, cfg_label in (("S1", "MR"), ("S2_ctrl", "B3_ctrl"), ("S2", "B3")):
        ct = ctrl_cost_totals[strat]
        checks = ct["test_checks"] if ct["test_checks"] > 0 else 1.0
        tot_sr = ct["save_ops"] + ct["restore_ops"]
        e3_cost_rows.append(
            {
                "strategy": strat,
                "config_label": cfg_label,
                "n_mutants": n_valid,
                "n_seeds": len(sens_seeds),
                "total_test_checks": int(ct["test_checks"]),
                "total_workflow_executions": int(ct["workflow_executions"]),
                "total_executed_steps": int(ct["executed_steps"]),
                "total_save_ops": int(ct["save_ops"]),
                "total_restore_ops": int(ct["restore_ops"]),
                "total_save_restore_ops": int(tot_sr),
                "total_elapsed_ms": round(ct["elapsed_ms"], 3),
                "mean_checks_per_mutant_seed": round(ct["test_checks"] / (n_valid * len(sens_seeds)), 2),
                "mean_wf_execs_per_check": round(ct["workflow_executions"] / checks, 3),
                "mean_steps_per_check": round(ct["executed_steps"] / checks, 3),
                "mean_save_restore_per_check": round(tot_sr / checks, 3),
                "mean_rtk_censored": round(float(statistics.mean(ctrl_rtk_cens[strat])), 2),
            }
        )

    # Persist outputs idempotently
    rewrite_runs_csv_for_exp(runs_out_path, "E3", e3_records)

    _write_csv(
        tables_dir / "e3.csv",
        E3_SUMMARY_COLUMNS,
        [[r[c] for c in E3_SUMMARY_COLUMNS] for r in summary_rows],
    )
    _write_csv(
        tables_dir / "e3_by_mutant.csv",
        E3_BY_MUTANT_COLUMNS,
        [[r[c] for c in E3_BY_MUTANT_COLUMNS] for r in by_mutant_rows],
    )
    _write_csv(
        tables_dir / "e3_stats.csv",
        E3_STATS_COLUMNS,
        [[r[c] for c in E3_STATS_COLUMNS] for r in stats_rows],
    )
    _write_csv(
        tables_dir / "e3_sensitivity_30seeds.csv",
        E3_SENS_SUMMARY_COLUMNS,
        [[r[c] for c in E3_SENS_SUMMARY_COLUMNS] for r in sens_summary],
    )
    _write_csv(
        tables_dir / "e3_sensitivity_by_mutant.csv",
        E3_BY_MUTANT_COLUMNS,
        [[r[c] for c in E3_BY_MUTANT_COLUMNS] for r in sens_by_mutant],
    )
    _write_csv(
        tables_dir / "e3_sensitivity_by_seed.csv",
        E3_SENS_BY_SEED_COLUMNS,
        [[r[c] for c in E3_SENS_BY_SEED_COLUMNS] for r in sens_by_seed],
    )
    _write_csv(
        tables_dir / "e3_sensitivity_stats.csv",
        E3_STATS_COLUMNS,
        [[r[c] for c in E3_STATS_COLUMNS] for r in sens_stats],
    )
    _write_csv(
        tables_dir / "e3_controlled_5seeds.csv",
        E3_SUMMARY_COLUMNS,
        [[r[c] for c in E3_SUMMARY_COLUMNS] for r in ctrl_5_summary],
    )
    _write_csv(
        tables_dir / "e3_controlled_30seeds.csv",
        E3_SENS_SUMMARY_COLUMNS,
        [[r[c] for c in E3_SENS_SUMMARY_COLUMNS] for r in ctrl_30_summary],
    )
    _write_csv(
        tables_dir / "e3_controlled_by_mutant.csv",
        E3_BY_MUTANT_COLUMNS,
        [[r[c] for c in E3_BY_MUTANT_COLUMNS] for r in ctrl_30_by_mutant],
    )
    _write_csv(
        tables_dir / "e3_controlled_by_seed.csv",
        E3_SENS_BY_SEED_COLUMNS,
        [[r[c] for c in E3_SENS_BY_SEED_COLUMNS] for r in ctrl_by_seed_rows],
    )
    _write_csv(
        tables_dir / "e3_controlled_stats.csv",
        E3_STATS_COLUMNS,
        [[r[c] for c in E3_STATS_COLUMNS] for r in (ctrl_5_stats + ctrl_30_stats)],
    )
    _write_csv(
        tables_dir / "e3_cost_comparison.csv",
        E3_COST_COLUMNS,
        [[r[c] for c in E3_COST_COLUMNS] for r in e3_cost_rows],
    )

    s2_ctrl_5_row = next(r for r in ctrl_5_summary if r["strategy"] == "S2_ctrl")
    plot_e3_kill_curve(
        summary_rows=[*summary_rows, s2_ctrl_5_row],
        seed_curves={**seed_curves, "S2_ctrl": ctrl_5_curves["S2_ctrl"]},
        checkpoints=checkpoints,
        out_pdf=figs_dir / "e3_kill_curve.pdf",
        out_png=figs_dir / "e3_kill_curve.png",
    )

    return {
        "n_valid_mutants": len(valid_mutants),
        "n_seeds": len(seeds),
        "n_sensitivity_seeds": len(sens_seeds),
        "n_records": len(e3_records),
        "summary_rows": summary_rows,
        "by_mutant_rows": by_mutant_rows,
        "stats_rows": stats_rows,
        "sens_summary_rows": sens_summary,
        "sens_by_mutant_rows": sens_by_mutant,
        "sens_by_seed_rows": sens_by_seed,
        "sens_stats_rows": sens_stats,
        "ctrl_5_summary_rows": ctrl_5_summary,
        "ctrl_30_summary_rows": ctrl_30_summary,
        "ctrl_stats_rows": ctrl_5_stats + ctrl_30_stats,
        "e3_cost_rows": e3_cost_rows,
        "seed_curves": seed_curves,
    }


def _print_summary(result: dict[str, Any], runs_out_path: Path, tables_dir: Path, figs_dir: Path) -> None:
    print(
        f"[E3] Completed {result['n_valid_mutants']} mutants x {result['n_seeds']} seeds "
        f"({result['n_records']} run records -> {runs_out_path})"
    )
    print("-" * 108)
    print(
        f"{'Strat':<6} {'Cfg':<4} {'kr@10':>7} {'kr@25':>7} {'kr@50':>7} {'kr@100':>8} "
        f"{'kr@300':>8} {'AUC':>8} {'MedMutRTK':>10} {'PoolMedRTK':>11}"
    )
    print("-" * 108)
    for r in result["summary_rows"]:
        print(
            f"{r['strategy']:<6} {r['config_label']:<4} {r['kr_10']:>7.4f} {r['kr_25']:>7.4f} "
            f"{r['kr_50']:>7.4f} {r['kr_100']:>8.4f} {r['kr_300']:>8.4f} {r['auc_norm']:>8.4f} "
            f"{r['median_mutant_rtk']:>10.2f} {r['pooled_median_rtk']:>11.2f}"
        )
    print("-" * 108)
    print("[E3] Statistical Tests (S1 vs S2, Holm-adjusted over 2 primary metrics):")
    for r in result["stats_rows"]:
        print(
            f"  - {r['metric']:<14}: S1={r['s1_mean']:.4f} vs S2={r['s2_mean']:.4f}, "
            f"W={r['wilcoxon_stat']:.2f}, p_raw={r['p_value']:.6g}, p_holm={r['p_value_holm']:.6g}, "
            f"A12={r['a12']:.4f} (trend>=0.56? {bool(r['meets_trend_threshold'])}, >=0.64? {bool(r['meets_a12_threshold'])})"
        )
    print(f"[E3] {result['n_sensitivity_seeds']}-Seed Sensitivity (S1 vs S2):")
    for r in result["sens_summary_rows"]:
        print(
            f"  - {r['strategy']} ({r['config_label']}): kr@10={r['kr_10']:.4f}, kr@25={r['kr_25']:.4f}, "
            f"kr@300={r['kr_300']:.4f}, AUC={r['auc_norm']:.4f} (std={r['seed_auc_std']:.4f}, "
            f"W/T/L={r['seed_auc_wins']}/{r['seed_auc_ties']}/{r['seed_auc_losses']})"
        )
    for r in result["sens_stats_rows"]:
        print(
            f"  - {r['metric']:<14}: p_raw={r['p_value']:.6g}, p_holm={r['p_value_holm']:.6g}, "
            f"A12={r['a12']:.4f}, sig005={bool(r['significant_005'])}"
        )
    print(f"[E3] Outputs -> {tables_dir}/e3*.csv & {figs_dir}/e3_kill_curve.pdf")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Experiment E3 (RQ3: S1 stratified vs. S2 random cut).")
    parser.add_argument("--config", type=Path, default=Path("configs/freeze.yaml"))
    parser.add_argument("--out", type=Path, default=Path("data/runs.csv"))
    parser.add_argument("--tables-dir", type=Path, default=Path("tables"))
    parser.add_argument("--figs-dir", type=Path, default=Path("figs"))
    args = parser.parse_args()

    result = run_e3(args.config, args.out, args.tables_dir, args.figs_dir)
    _print_summary(result, args.out, args.tables_dir, args.figs_dir)


if __name__ == "__main__":
    main()
