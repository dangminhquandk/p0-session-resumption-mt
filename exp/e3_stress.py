"""Multi-seed E2/E3 ranking stability stress harness across all seven methods (MR, B3_ctrl, B3, B5, B4, B2, B1)."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
import statistics
from typing import Any

import yaml

from base.baselines import evaluate_config_on_target, execute_mr_schedule
from exp.e3 import compute_normalized_auc
from exp.stats import holm_step_down, vargha_delaney_a12, wilcoxon_paired
from gen.cuts import validate_cuts_against_config
from gen.inputs import generate_inputs
from gen.schedules import generate_s1_schedules, generate_s2_controlled_schedules, generate_s2_schedules
from mut.filter import screen_all_mutants

MULTISEED_RANKING_COLUMNS: tuple[str, ...] = (
    "seed",
    "mr_killed",
    "mr_kr300",
    "mr_auc",
    "mr_mean_rtk",
    "b3_ctrl_killed",
    "b3_ctrl_auc",
    "b3_killed",
    "b3_kr300",
    "b3_auc",
    "b3_mean_rtk",
    "b5_killed",
    "b5_kr300",
    "b4_killed",
    "b4_kr300",
    "b2_killed",
    "b2_kr300",
    "b1_killed",
    "b1_kr300",
    "a12_mr_vs_b1",
    "a12_mr_vs_b2",
    "a12_mr_vs_b4",
    "p_holm_mr_vs_b2",
    "p_holm_mr_vs_b4",
    "strict_kill_rank_holds",
)


def _run_schedule_strategy(
    schedules: list[Any],
    bf: Any,
    sf: Any,
    norm_level: str,
) -> tuple[int, int]:
    for idx_r, sched in enumerate(schedules, start=1):
        if execute_mr_schedule(sched, backend_factory=bf, session_factory=sf, norm_level=norm_level).killed:
            return 1, idx_r
    return 0, 0


def run_multiseed_ranking(
    config_path: Path,
    out_csv: Path,
    max_seeds: int | None = None,
    verbose: bool = True,
) -> list[dict[str, Any]]:
    """Evaluate MR (S1), B3 (S2), B4, B2, and B1 across all sensitivity seeds."""
    with config_path.open("r", encoding="utf-8") as handle:
        cfg = yaml.safe_load(handle)
    validate_cuts_against_config(cfg)

    base_seed = int(cfg["base_seed"])
    budget = int(cfg.get("e3_budget_per_mutant", 300))
    checkpoints = [int(c) for c in cfg.get("e3_checkpoints", [10, 25, 50, 100, 300])]
    norm_level = str(cfg.get("default_norm_level", "N3"))
    n_screen = int(cfg.get("e2_screening_inputs", 50))
    n_eval = int(cfg.get("e2_eval_inputs", 50))
    seeds = [int(s) for s in cfg.get("e3_sensitivity_seeds", [101 * i for i in range(1, 31)])]
    if max_seeds is not None:
        seeds = seeds[:max_seeds]

    _, valid_mutants = screen_all_mutants(n_inputs=n_screen, base_seed=base_seed, norm_level=norm_level)
    n_valid = len(valid_mutants)
    inputs_by_wf = {
        "A": generate_inputs("A", n_eval, seed=base_seed + 2100),
        "B": generate_inputs("B", n_eval, seed=base_seed + 2200),
    }

    # B1 is deterministic across schedule seeds on the fixed evaluation inputs.
    b1_kill_vec: list[float] = []
    for spec in valid_mutants:
        bf, sf = spec.make_factories()
        out_b1 = evaluate_config_on_target(
            config_name="B1",
            workflow_id=spec.workflow,
            inputs=inputs_by_wf[spec.workflow],
            budget=budget,
            seed=base_seed + (2100 if spec.workflow == "A" else 2200),
            backend_factory=bf,
            session_factory=sf,
            norm_level=norm_level,
        )
        b1_kill_vec.append(float(out_b1.killed))
    b1_killed_total = int(sum(b1_kill_vec))

    rows: list[dict[str, Any]] = []
    for seed in seeds:
        s1_scheds = {wf: generate_s1_schedules(wf, inputs_by_wf[wf], budget=budget, seed=seed) for wf in ("A", "B")}
        s2_ctrl_scheds = {wf: generate_s2_controlled_schedules(wf, inputs_by_wf[wf], budget=budget, seed=seed) for wf in ("A", "B")}
        s2_scheds = {wf: generate_s2_schedules(wf, inputs_by_wf[wf], budget=budget, seed=seed) for wf in ("A", "B")}

        mr_kills: list[float] = []
        mr_rtks: list[int] = []
        b3_ctrl_kills: list[float] = []
        b3_ctrl_rtks: list[int] = []
        b3_kills: list[float] = []
        b3_rtks: list[int] = []
        b5_kills: list[float] = []
        b4_kills: list[float] = []
        b2_kills: list[float] = []

        for spec in valid_mutants:
            bf, sf = spec.make_factories()
            wf = spec.workflow

            k_mr, rtk_mr = _run_schedule_strategy(s1_scheds[wf], bf, sf, norm_level)
            mr_kills.append(float(k_mr))
            mr_rtks.append(rtk_mr if k_mr else budget + 1)

            k_b3c, rtk_b3c = _run_schedule_strategy(s2_ctrl_scheds[wf], bf, sf, norm_level)
            b3_ctrl_kills.append(float(k_b3c))
            b3_ctrl_rtks.append(rtk_b3c if k_b3c else budget + 1)

            k_b3, rtk_b3 = _run_schedule_strategy(s2_scheds[wf], bf, sf, norm_level)
            b3_kills.append(float(k_b3))
            b3_rtks.append(rtk_b3 if k_b3 else budget + 1)

            out_b5 = evaluate_config_on_target(
                config_name="B5",
                workflow_id=wf,
                inputs=inputs_by_wf[wf],
                budget=budget,
                seed=seed,
                backend_factory=bf,
                session_factory=sf,
                norm_level=norm_level,
            )
            b5_kills.append(float(out_b5.killed))

            out_b4 = evaluate_config_on_target(
                config_name="B4",
                workflow_id=wf,
                inputs=inputs_by_wf[wf],
                budget=budget,
                seed=seed,
                backend_factory=bf,
                session_factory=sf,
                norm_level=norm_level,
            )
            b4_kills.append(float(out_b4.killed))

            out_b2 = evaluate_config_on_target(
                config_name="B2",
                workflow_id=wf,
                inputs=inputs_by_wf[wf],
                budget=budget,
                seed=seed,
                backend_factory=bf,
                session_factory=sf,
                norm_level=norm_level,
            )
            b2_kills.append(float(out_b2.killed))

        mr_killed = int(sum(mr_kills))
        b3_ctrl_killed = int(sum(b3_ctrl_kills))
        b3_killed = int(sum(b3_kills))
        b5_killed = int(sum(b5_kills))
        b4_killed = int(sum(b4_kills))
        b2_killed = int(sum(b2_kills))

        mr_cp = [sum(1.0 for r in mr_rtks if r <= c) / float(n_valid) for c in checkpoints]
        b3_ctrl_cp = [sum(1.0 for r in b3_ctrl_rtks if r <= c) / float(n_valid) for c in checkpoints]
        b3_cp = [sum(1.0 for r in b3_rtks if r <= c) / float(n_valid) for c in checkpoints]
        mr_auc = round(compute_normalized_auc(mr_cp, checkpoints, budget), 6)
        b3_ctrl_auc = round(compute_normalized_auc(b3_ctrl_cp, checkpoints, budget), 6)
        b3_auc = round(compute_normalized_auc(b3_cp, checkpoints, budget), 6)

        _, p_b1 = wilcoxon_paired(mr_kills, b1_kill_vec, alternative="two-sided")
        _, p_b2 = wilcoxon_paired(mr_kills, b2_kills, alternative="two-sided")
        _, p_b4 = wilcoxon_paired(mr_kills, b4_kills, alternative="two-sided")
        _, p_b2_holm, p_b4_holm = holm_step_down([p_b1, p_b2, p_b4])

        a12_b1 = round(vargha_delaney_a12(mr_kills, b1_kill_vec), 4)
        a12_b2 = round(vargha_delaney_a12(mr_kills, b2_kills), 4)
        a12_b4 = round(vargha_delaney_a12(mr_kills, b4_kills), 4)
        rank_ok = int(mr_killed == b3_ctrl_killed == b3_killed == n_valid and mr_killed > b5_killed > b4_killed > b2_killed > b1_killed_total)

        row = {
            "seed": seed,
            "mr_killed": mr_killed,
            "mr_kr300": round(mr_killed / float(n_valid), 4),
            "mr_auc": mr_auc,
            "mr_mean_rtk": round(float(statistics.mean(mr_rtks)), 2),
            "b3_ctrl_killed": b3_ctrl_killed,
            "b3_ctrl_auc": b3_ctrl_auc,
            "b3_killed": b3_killed,
            "b3_kr300": round(b3_killed / float(n_valid), 4),
            "b3_auc": b3_auc,
            "b3_mean_rtk": round(float(statistics.mean(b3_rtks)), 2),
            "b5_killed": b5_killed,
            "b5_kr300": round(b5_killed / float(n_valid), 4),
            "b4_killed": b4_killed,
            "b4_kr300": round(b4_killed / float(n_valid), 4),
            "b2_killed": b2_killed,
            "b2_kr300": round(b2_killed / float(n_valid), 4),
            "b1_killed": b1_killed_total,
            "b1_kr300": round(b1_killed_total / float(n_valid), 4),
            "a12_mr_vs_b1": a12_b1,
            "a12_mr_vs_b2": a12_b2,
            "a12_mr_vs_b4": a12_b4,
            "p_holm_mr_vs_b2": round(p_b2_holm, 8),
            "p_holm_mr_vs_b4": round(p_b4_holm, 8),
            "strict_kill_rank_holds": rank_ok,
        }
        rows.append(row)

    out_csv.parent.mkdir(parents=True, exist_ok=True)
    with out_csv.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(MULTISEED_RANKING_COLUMNS)
        for row in rows:
            writer.writerow([row[col] for col in MULTISEED_RANKING_COLUMNS])

    if any(r["strict_kill_rank_holds"] != 1 for r in rows):
        raise AssertionError("Multi-seed ranking invariant MR=B3_ctrl=B3(34) > B5 > B4 > B2 > B1 failed on at least one seed")

    if verbose:
        n_ok = sum(r["strict_kill_rank_holds"] for r in rows)
        print(
            f"[STRESS-E3] Verified {len(rows)} seeds: strict ranking MR=B3_ctrl=B3=34 > B5 > B4 > B2 > B1 held on {n_ok}/{len(rows)} seeds -> {out_csv}"
        )
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description="Run multi-seed E2/E3 ranking stability stress check.")
    parser.add_argument("--config", type=Path, default=Path("configs/freeze.yaml"))
    parser.add_argument("--out", type=Path, default=Path("tables/e2_e3_multiseed_ranking.csv"))
    parser.add_argument("--max-seeds", type=int, default=None)
    args = parser.parse_args()
    run_multiseed_ranking(args.config, args.out, max_seeds=args.max_seeds, verbose=True)


if __name__ == "__main__":
    main()
