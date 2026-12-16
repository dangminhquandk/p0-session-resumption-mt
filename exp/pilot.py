"""17/12 Pilot Runner: 5-mutant effect-size pilot for MR vs baselines, S1 vs S2, and Z0-Z2 noise."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
from typing import Any

import yaml

from base.baselines import evaluate_config_on_target, execute_mr_schedule
from exp.stats import vargha_delaney_a12
from gen.inputs import generate_inputs
from gen.schedules import generate_s1_schedules, generate_s2_schedules
from mr.noise import make_noisy_factories
from mr.relations import check_mr1
from mut.filter import get_all_mutants

PILOT_MUTANT_IDS: tuple[str, ...] = ("M01_A1", "M04_A", "M11_A", "M13_B", "M05_B")
PILOT_COLUMNS: tuple[str, ...] = (
    "mutant_id",
    "workflow",
    "fault_class",
    "mr_killed",
    "mr_runs_to_kill",
    "b1_killed",
    "b2_killed",
    "b4_killed",
    "s1_auc",
    "s2_mean_auc",
)


def _normalized_auc(curve: list[float], checkpoints: list[int], budget: int) -> float:
    """Compute normalized trapezoidal AUC in [0, 1] over run checkpoints."""
    xs = [0] + checkpoints
    ys = [0.0] + curve
    area = 0.0
    for i in range(1, len(xs)):
        area += 0.5 * (ys[i - 1] + ys[i]) * (xs[i] - xs[i - 1])
    return area / float(budget)


def _eval_schedule_auc(
    mutant_spec: Any,
    schedules: list[Any],
    checkpoints: list[int],
    budget: int,
) -> float:
    bf, sf = mutant_spec.make_factories()
    runs_to_kill = budget + 1
    for run_idx, sched in enumerate(schedules[:budget], start=1):
        res = execute_mr_schedule(
            sched,
            backend_factory=bf,
            session_factory=sf,
            norm_level="N3",
        )
        if res.killed == 1:
            runs_to_kill = run_idx
            break
    curve = [1.0 if runs_to_kill <= cp else 0.0 for cp in checkpoints]
    return _normalized_auc(curve, checkpoints, budget)


def run_pilot(config_path: Path, out_csv: Path) -> dict[str, Any]:
    """Run the 5-mutant pilot and verify S2, Z0-Z2 noise, and effect-size estimation."""
    with config_path.open("r", encoding="utf-8") as handle:
        cfg = yaml.safe_load(handle)

    base_seed = int(cfg["base_seed"])
    n_inputs = int(cfg.get("e2_screening_inputs", 50))
    budget = int(cfg.get("e3_budget_per_mutant", 300))
    checkpoints = [int(x) for x in cfg.get("e3_checkpoints", [10, 25, 50, 100, 300])]
    seeds = [int(x) for x in cfg.get("e3_seeds", [101, 202, 303, 404, 505])]

    inputs_by_wf = {
        "A": generate_inputs("A", n_inputs, seed=base_seed + 2100),
        "B": generate_inputs("B", n_inputs, seed=base_seed + 2200),
    }
    spec_map = {m.mutant_id: m for m in get_all_mutants()}

    pilot_rows: list[list[Any]] = []
    mr_kills: list[float] = []
    b1_kills: list[float] = []
    b2_kills: list[float] = []
    b4_kills: list[float] = []
    s1_aucs: list[float] = []
    s2_aucs: list[float] = []

    for mid in PILOT_MUTANT_IDS:
        spec = spec_map[mid]
        bf, sf = spec.make_factories()
        wf_inputs = inputs_by_wf[spec.workflow]

        res_by_cfg = {
            name: evaluate_config_on_target(
                name,
                spec.workflow,
                wf_inputs,
                budget=budget,
                seed=base_seed + 3000,
                backend_factory=bf,
                session_factory=sf,
            )
            for name in ("MR", "B1", "B2", "B4")
        }

        s1_scheds = generate_s1_schedules(spec.workflow, wf_inputs, budget=budget, seed=base_seed + 3100)
        s1_auc = _eval_schedule_auc(spec, s1_scheds, checkpoints, budget)

        seed_aucs = []
        for s in seeds:
            s2_scheds = generate_s2_schedules(spec.workflow, wf_inputs, budget=budget, seed=s)
            seed_aucs.append(_eval_schedule_auc(spec, s2_scheds, checkpoints, budget))
        s2_mean_auc = sum(seed_aucs) / len(seed_aucs)

        mr_kills.append(float(res_by_cfg["MR"].killed))
        b1_kills.append(float(res_by_cfg["B1"].killed))
        b2_kills.append(float(res_by_cfg["B2"].killed))
        b4_kills.append(float(res_by_cfg["B4"].killed))
        s1_aucs.append(s1_auc)
        s2_aucs.append(s2_mean_auc)

        pilot_rows.append(
            [
                spec.mutant_id,
                spec.workflow,
                spec.fault_class,
                res_by_cfg["MR"].killed,
                res_by_cfg["MR"].runs_to_kill,
                res_by_cfg["B1"].killed,
                res_by_cfg["B2"].killed,
                res_by_cfg["B4"].killed,
                f"{s1_auc:.4f}",
                f"{s2_mean_auc:.4f}",
            ]
        )

    # Verify noise Z0-Z2 on clean A & B (N0 flags volatile drift under Z2 while N3 remains 0 false alarms)
    noise_check: dict[str, tuple[int, int]] = {}
    for nl in ("Z0", "Z1", "Z2"):
        n0_fa = 0
        n3_fa = 0
        for wf_idx, wf in enumerate(("A", "B")):
            inp = inputs_by_wf[wf][0]
            bf_n, sf_n = make_noisy_factories(nl, seed=base_seed + 4000 + wf_idx)
            n0_fa += check_mr1(wf, inp, 1, norm_level="N0", clock_seed=10, backend_factory=bf_n, session_factory=sf_n).killed
            n3_fa += check_mr1(wf, inp, 1, norm_level="N3", clock_seed=10, backend_factory=bf_n, session_factory=sf_n).killed
        noise_check[nl] = (n0_fa, n3_fa)

    out_csv.parent.mkdir(parents=True, exist_ok=True)
    with out_csv.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(PILOT_COLUMNS)
        writer.writerows(pilot_rows)

    return {
        "n_mutants": len(pilot_rows),
        "a12_mr_vs_b1": vargha_delaney_a12(mr_kills, b1_kills),
        "a12_mr_vs_b2": vargha_delaney_a12(mr_kills, b2_kills),
        "a12_mr_vs_b4": vargha_delaney_a12(mr_kills, b4_kills),
        "a12_s1_vs_s2_auc": vargha_delaney_a12(s1_aucs, s2_aucs),
        "noise_check": noise_check,
        "out_csv": str(out_csv),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run 17/12 5-mutant pilot and effect-size check.")
    parser.add_argument("--config", type=Path, default=Path("configs/default.yaml"))
    parser.add_argument("--out", type=Path, default=Path("tables/pilot_5_mutants.csv"))
    args = parser.parse_args()
    summary = run_pilot(args.config, args.out)
    print(f"[Pilot 17/12] Completed {summary['n_mutants']} mutants -> {summary['out_csv']}")
    print(
        f"  Effect sizes (A12): MR_vs_B1={summary['a12_mr_vs_b1']:.3f}, "
        f"MR_vs_B2={summary['a12_mr_vs_b2']:.3f}, MR_vs_B4={summary['a12_mr_vs_b4']:.3f}, "
        f"S1_vs_S2_AUC={summary['a12_s1_vs_s2_auc']:.3f}"
    )
    print(f"  Noise check (N0_fa, N3_fa): {summary['noise_check']}")


if __name__ == "__main__":
    main()
