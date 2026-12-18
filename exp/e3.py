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
from exp.stats import holm_step_down, vargha_delaney_a12, wilcoxon_paired
from gen.cuts import validate_cuts_against_config
from gen.inputs import generate_inputs
from gen.schedules import InterruptionSchedule, generate_s1_schedules, generate_s2_schedules
from mut.filter import screen_all_mutants

E3_STRATEGIES: tuple[tuple[str, str], ...] = (
    ("S1", "MR"),
    ("S2", "B3"),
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
    """Execute ``schedules`` sequentially until the first kill or budget exhaustion."""
    t0 = time.perf_counter()
    if not schedules:
        return (
            0,
            0,
            RunRecord(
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
                time_ms=(time.perf_counter() - t0) * 1000.0,
                norm_level=norm_level,
                noise_level=noise_level,
            ),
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
            return 1, run_idx, rec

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
    return 0, 0, rec


def _aggregate_by_mutant_and_summary(
    valid_mutants: Sequence[Any],
    outcomes: dict[str, dict[str, list[tuple[int, int]]]],
    checkpoints: Sequence[int],
    n_seeds: int,
    budget: int,
) -> tuple[list[dict[str, Any]], dict[tuple[str, str], dict[str, Any]], list[dict[str, Any]], dict[str, list[list[float]]]]:
    """Aggregate per-mutant curves, overall summary rows, and per-seed curves for a seed set."""
    by_mutant_rows: list[dict[str, Any]] = []
    by_mutant_lookup: dict[tuple[str, str], dict[str, Any]] = {}
    for spec in valid_mutants:
        mid = spec.mutant_id
        for strat, _ in E3_STRATEGIES:
            seed_pairs = outcomes[strat][mid]
            cp_rates: list[float] = []
            for cp in checkpoints:
                rate = sum(1.0 for k, r in seed_pairs if k == 1 and 1 <= r <= cp) / float(n_seeds)
                cp_rates.append(round(rate, 4))

            for idx in range(len(cp_rates) - 1):
                if cp_rates[idx] > cp_rates[idx + 1]:
                    raise AssertionError(
                        f"Non-monotonic kill curve for {mid} ({strat}): {cp_rates}"
                    )

            auc_val = round(compute_normalized_auc(cp_rates, checkpoints, budget), 6)
            censored_rtks = [r if k == 1 else budget + 1 for k, r in seed_pairs]

            row = {
                "mutant_id": mid,
                "operator_id": spec.operator_id,
                "workflow": spec.workflow,
                "fault_class": spec.fault_class,
                "strategy": strat,
                "kr_10": cp_rates[0],
                "kr_25": cp_rates[1],
                "kr_50": cp_rates[2],
                "kr_100": cp_rates[3],
                "kr_300": cp_rates[4],
                "auc_norm": auc_val,
                "median_runs_to_kill": round(float(statistics.median(censored_rtks)), 2),
                "mean_runs_to_kill": round(float(statistics.mean(censored_rtks)), 2),
                "min_runs_to_kill": int(min(censored_rtks)),
                "max_runs_to_kill": int(max(censored_rtks)),
            }
            by_mutant_rows.append(row)
            by_mutant_lookup[(strat, mid)] = row

    summary_rows: list[dict[str, Any]] = []
    seed_curves: dict[str, list[list[float]]] = {}
    n_valid = len(valid_mutants)

    for strat, cfg_label in E3_STRATEGIES:
        strat_rows = [by_mutant_lookup[(strat, m.mutant_id)] for m in valid_mutants]
        mean_cp_rates = [
            round(float(statistics.mean(r[f"kr_{cp}"] for r in strat_rows)), 4)
            for cp in checkpoints
        ]
        for idx in range(len(mean_cp_rates) - 1):
            if mean_cp_rates[idx] > mean_cp_rates[idx + 1]:
                raise AssertionError(f"Non-monotonic aggregate curve for {strat}: {mean_cp_rates}")

        auc_agg = round(compute_normalized_auc(mean_cp_rates, checkpoints, budget), 4)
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
                "kr_10": mean_cp_rates[0],
                "kr_25": mean_cp_rates[1],
                "kr_50": mean_cp_rates[2],
                "kr_100": mean_cp_rates[3],
                "kr_300": mean_cp_rates[4],
                "auc_norm": auc_agg,
                "median_mutant_rtk": round(float(statistics.median(r["median_runs_to_kill"] for r in strat_rows)), 2),
                "mean_mutant_rtk": round(float(statistics.mean(r["mean_runs_to_kill"] for r in strat_rows)), 2),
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


def _compute_e3_stats(
    valid_mutants: Sequence[Any],
    by_mutant_lookup: dict[tuple[str, str], dict[str, Any]],
    a12_threshold: float,
    a12_trend_threshold: float,
) -> list[dict[str, Any]]:
    """Compute paired Wilcoxon, Vargha-Delaney A12, and Holm-adjusted p-values for S1 vs S2."""
    n_valid = len(valid_mutants)
    s1_kr300 = [float(by_mutant_lookup[("S1", m.mutant_id)]["kr_300"]) for m in valid_mutants]
    s2_kr300 = [float(by_mutant_lookup[("S2", m.mutant_id)]["kr_300"]) for m in valid_mutants]
    s1_auc = [float(by_mutant_lookup[("S1", m.mutant_id)]["auc_norm"]) for m in valid_mutants]
    s2_auc = [float(by_mutant_lookup[("S2", m.mutant_id)]["auc_norm"]) for m in valid_mutants]

    raw_stats: list[dict[str, Any]] = []
    raw_pvals: list[float] = []
    for metric_name, v1, v2 in (
        ("kill_rate_300", s1_kr300, s2_kr300),
        ("auc_norm", s1_auc, s2_auc),
    ):
        w_stat, p_val = wilcoxon_paired(v1, v2, alternative="two-sided")
        a12 = vargha_delaney_a12(v1, v2)
        raw_pvals.append(p_val)
        raw_stats.append(
            {
                "comparison": "S1 vs S2",
                "metric": metric_name,
                "n_mutants": n_valid,
                "s1_mean": round(float(statistics.mean(v1)), 4),
                "s2_mean": round(float(statistics.mean(v2)), 4),
                "s1_median": round(float(statistics.median(v1)), 4),
                "s2_median": round(float(statistics.median(v2)), 4),
                "wilcoxon_stat": round(w_stat, 4),
                "p_value": round(p_val, 8),
                "a12": round(a12, 4),
                "threshold_a12": a12_threshold,
                "trend_threshold_a12": a12_trend_threshold,
                "meets_a12_threshold": int(a12 >= a12_threshold),
                "meets_trend_threshold": int(a12 >= a12_trend_threshold),
            }
        )

    adj_pvals = holm_step_down(raw_pvals)
    stats_rows: list[dict[str, Any]] = []
    for entry, p_adj in zip(raw_stats, adj_pvals):
        entry["p_value_holm"] = round(p_adj, 8)
        entry["significant_005"] = int(p_adj < 0.05)
        stats_rows.append(entry)
    return stats_rows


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

            cp_rates = [
                round(sum(1.0 for k, r in seed_pairs if k == 1 and 1 <= r <= cp) / float(n_valid), 4)
                for cp in checkpoints
            ]
            auc_seed = round(compute_normalized_auc(cp_rates, checkpoints, budget), 6)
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

    plot_e3_kill_curve(
        summary_rows=summary_rows,
        seed_curves=seed_curves,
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
