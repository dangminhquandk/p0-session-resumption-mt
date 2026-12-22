"""Experiment E2 (RQ2): Fault detection comparison (MR1-MR5 vs B1, B2, B4), MR ablation, and field localization."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
import statistics
from typing import Any

import yaml

from base.baselines import EvalOutcome, evaluate_config_on_target
from exp.plots import plot_e2_kill_by_class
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
from mut.filter import screen_all_mutants
from mut.registry import FAULT_CLASSES, MutantSpec

PRIMARY_CONFIGS: tuple[str, ...] = ("MR", "B1", "B2", "B4", "B5")
ABLATION_CONFIGS: tuple[str, ...] = ("MR_no_MR2", "MR_no_MR3", "MR_no_MR4", "MR_no_MR5")
ABLATION_DROPPED_MAP: dict[str, str] = {
    "MR": "none",
    "MR_no_MR2": "MR2",
    "MR_no_MR3": "MR3",
    "MR_no_MR4": "MR4",
    "MR_no_MR5": "MR5",
    "B4": "MR2;MR3;MR4;MR5",
}

E2_OVERALL_COLUMNS: tuple[str, ...] = (
    "config",
    "n_mutants",
    "killed",
    "kill_rate",
    "kill_rate_pct",
    "golden_false_alarms",
    "mean_runs_to_kill_killed",
    "median_runs_to_kill_killed",
    "total_runs_executed",
)

E2_BY_CLASS_COLUMNS: tuple[str, ...] = (
    "fault_class",
    "n_mutants",
    "mr_killed",
    "mr_kill_rate",
    "b1_killed",
    "b1_kill_rate",
    "b2_killed",
    "b2_kill_rate",
    "b4_killed",
    "b4_kill_rate",
    "b5_killed",
    "b5_kill_rate",
)

E2_MATRIX_COLUMNS: tuple[str, ...] = (
    "mutant_id",
    "operator_id",
    "workflow",
    "fault_class",
    "MR_killed",
    "MR_runs_to_kill",
    "MR_violated",
    "MR_cut_k",
    "MR_cut_class",
    "MR_diff_fields",
    "B1_killed",
    "B1_runs_to_kill",
    "B2_killed",
    "B2_runs_to_kill",
    "B4_killed",
    "B4_runs_to_kill",
    "B5_killed",
    "B5_runs_to_kill",
    "uniquely_killed_by",
)

E2_COST_COLUMNS: tuple[str, ...] = (
    "config",
    "n_mutants",
    "killed",
    "kill_rate_pct",
    "golden_false_alarms",
    "total_test_checks",
    "total_workflow_executions",
    "total_executed_steps",
    "total_save_ops",
    "total_restore_ops",
    "total_save_restore_ops",
    "total_elapsed_ms",
    "mean_elapsed_ms_per_mutant",
    "mean_rtk_killed",
    "median_rtk_killed",
    "mean_rtk_penalized",
    "mean_wf_execs_per_check",
    "mean_steps_per_check",
    "mean_save_restore_per_check",
)

E2_LOCALIZATION_COLUMNS: tuple[str, ...] = (
    "mutant_id",
    "operator_id",
    "workflow",
    "fault_class",
    "mr_violated",
    "cut_k",
    "cut_class",
    "runs_to_kill",
    "n_diff_fields",
    "diff_fields",
    "expected_domain",
    "domain_localized",
)

_EXPECTED_LOCALIZATION_SPEC: dict[str, tuple[str, tuple[str, ...]]] = {
    "data_loss": (
        "data_fields",
        ("personal_info.", "dependents", "file_hash", "attachment_name", "items", "total_amount", "customer_balance", "inventory_stock"),
    ),
    "identity": (
        "identity_or_op_receipt",
        ("owner", "cross_user_restore_allowed", "alt_device_restore_rejected", "submission_ids", "submitted_count", "ledger_count", "ledger_entry_ids", "order_id"),
    ),
    "step_offset": (
        "step_progress",
        ("current_step", "unordered_tags", "declared", "confirmed", "final_record", "final_order", "submitted_count", "ledger_count"),
    ),
    "multiplicity": (
        "effect_multiplicity",
        ("submission_ids", "submitted_count", "ledger_count", "ledger_entry_ids", "order_id", "customer_balance", "inventory_stock", "items", "total_amount"),
    ),
    "dependency_connectivity": (
        "entity_links_or_ledger",
        ("inventory_stock", "items", "personal_info.email", "file_hash", "dependents", "ledger_count", "ledger_entry_ids", "order_id"),
    ),
    "control_dependence": (
        "branch_control",
        ("dependents", "personal_info.has_dependents", "unordered_tags"),
    ),
    "schema_expiry_atomicity": (
        "schema_expiry_draft",
        ("personal_info.", "inventory_stock", "items", "owner", "attachment_name", "file_hash"),
    ),
    "pattern_based": (
        "workflow_specific",
        ("declared", "dependents", "submission_ids", "submitted_count", "inventory_stock", "items", "file_hash", "customer_balance", "ledger_count", "ledger_entry_ids", "order_id", "confirmed"),
    ),
}

E2_ABLATION_COLUMNS: tuple[str, ...] = (
    "config",
    "dropped_mr",
    "n_mutants",
    "killed",
    "kill_rate",
    "mutants_lost_vs_mr",
    "lost_mutant_ids",
)

E2_STATS_COLUMNS: tuple[str, ...] = (
    "comparison",
    "metric",
    "test_method",
    "n_mutants",
    "mr_mean",
    "baseline_mean",
    "diff_mean",
    "ci_low",
    "ci_high",
    "mcnemar_b",
    "mcnemar_c",
    "wilcoxon_stat",
    "p_value",
    "p_value_holm",
    "a12",
    "threshold_a12",
    "meets_a12_threshold",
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


def _outcome_to_record(
    outcome: EvalOutcome,
    mutant_id: str,
    seed: int,
    norm_level: str,
    noise_level: str,
) -> RunRecord:
    return RunRecord(
        exp="E2",
        workflow=outcome.workflow_id,
        mutant_id=mutant_id,
        config=outcome.config,
        strategy=outcome.strategy,
        seed=seed,
        schedule_id=outcome.schedule_id,
        cut_k=outcome.cut_k,
        cut_class=outcome.cut_class,
        n_interrupts=outcome.n_interrupts,
        killed=outcome.killed,
        mr_violated=outcome.mr_violated,
        diff_fields=";".join(outcome.diff_fields),
        runs_to_kill=outcome.runs_to_kill,
        time_ms=outcome.elapsed_ms,
        norm_level=norm_level,
        noise_level=noise_level,
    )


def run_e2(
    config_path: Path,
    runs_out_path: Path,
    tables_dir: Path,
    figs_dir: Path,
) -> dict[str, Any]:
    """Execute Experiment E2 (RQ2) and write CSV tables, figures, and runs.csv rows."""
    cfg = _load_config(config_path)
    validate_cuts_against_config(cfg)

    base_seed = int(cfg["base_seed"])
    budget = int(cfg.get("e2_max_runs_per_mutant", 300))
    norm_level = str(cfg.get("default_norm_level", "N3"))
    noise_level = str(cfg.get("default_noise_level", "Z0"))
    a12_threshold = float(cfg.get("statistics", {}).get("a12_threshold", 0.64))

    n_screen_inputs = int(cfg.get("e2_screening_inputs", 50))
    n_eval_inputs = int(cfg.get("e2_eval_inputs", 50))
    wf_seeds = {"A": base_seed + 2100, "B": base_seed + 2200}
    inputs_by_wf = {
        "A": generate_inputs("A", n_eval_inputs, seed=wf_seeds["A"]),
        "B": generate_inputs("B", n_eval_inputs, seed=wf_seeds["B"]),
    }

    e2_records: list[RunRecord] = []

    # Step 1: Verify 0 false alarms on golden A & B across MR, B1, B2, B4
    golden_false_alarms: dict[str, int] = {c: 0 for c in PRIMARY_CONFIGS}
    for wf in ("A", "B"):
        for cfg_name in PRIMARY_CONFIGS:
            out = evaluate_config_on_target(
                config_name=cfg_name,
                workflow_id=wf,
                inputs=inputs_by_wf[wf],
                budget=budget,
                seed=wf_seeds[wf],
                norm_level=norm_level,
            )
            golden_false_alarms[cfg_name] += out.killed
            e2_records.append(
                _outcome_to_record(
                    outcome=out,
                    mutant_id="",
                    seed=wf_seeds[wf],
                    norm_level=norm_level,
                    noise_level=noise_level,
                )
            )
            if out.killed != 0:
                raise AssertionError(
                    f"Golden SUT false alarm in E2 for workflow={wf}, config={cfg_name}: {out}"
                )

    # Step 2: Screen 36 mutants on n_screen_inputs random inputs & persist manifest
    manifest_rows, valid_mutants = screen_all_mutants(
        n_inputs=n_screen_inputs,
        base_seed=base_seed,
        norm_level=norm_level,
        manifest_out=tables_dir / "mutants_manifest.csv",
    )

    # Evaluate primary configs and MR ablations on every valid mutant
    outcomes_by_cfg: dict[str, dict[str, EvalOutcome]] = {
        c: {} for c in PRIMARY_CONFIGS + ABLATION_CONFIGS
    }
    for spec in valid_mutants:
        bf, sf = spec.make_factories()
        wf_seed = wf_seeds[spec.workflow]
        wf_inputs = inputs_by_wf[spec.workflow]
        for cfg_name in PRIMARY_CONFIGS + ABLATION_CONFIGS:
            out = evaluate_config_on_target(
                config_name=cfg_name,
                workflow_id=spec.workflow,
                inputs=wf_inputs,
                budget=budget,
                seed=wf_seed,
                backend_factory=bf,
                session_factory=sf,
                norm_level=norm_level,
            )
            outcomes_by_cfg[cfg_name][spec.mutant_id] = out
            e2_records.append(
                _outcome_to_record(
                    outcome=out,
                    mutant_id=spec.mutant_id,
                    seed=wf_seed,
                    norm_level=norm_level,
                    noise_level=noise_level,
                )
            )

    # Step 3: Overall summary & 6-metric cost table
    n_valid = len(valid_mutants)
    overall_rows: list[dict[str, Any]] = []
    cost_rows: list[dict[str, Any]] = []
    for cfg_name in PRIMARY_CONFIGS:
        outs = [outcomes_by_cfg[cfg_name][m.mutant_id] for m in valid_mutants]
        killed_count = sum(o.killed for o in outs)
        kill_rate = round(killed_count / n_valid, 4)
        rtk_killed = [o.runs_to_kill for o in outs if o.killed == 1]
        rtk_censored = [o.runs_to_kill if o.killed == 1 else (budget + 1) for o in outs]
        mean_rtk = round(float(statistics.mean(rtk_killed)), 2) if rtk_killed else 0.0
        median_rtk = round(float(statistics.median(rtk_killed)), 2) if rtk_killed else 0.0
        mean_rtk_cens = round(float(statistics.mean(rtk_censored)), 2)
        total_runs = sum(o.runs_executed for o in outs)
        total_wf_execs = sum(o.workflow_executions for o in outs)
        total_steps = sum(o.executed_steps for o in outs)
        total_saves = sum(o.save_ops for o in outs)
        total_restores = sum(o.restore_ops for o in outs)
        total_sr = sum(o.save_restore_ops for o in outs)
        total_ms = sum(o.elapsed_ms for o in outs)
        denom_checks = float(total_runs) if total_runs > 0 else 1.0

        overall_rows.append(
            {
                "config": cfg_name,
                "n_mutants": n_valid,
                "killed": killed_count,
                "kill_rate": kill_rate,
                "kill_rate_pct": f"{kill_rate * 100:.2f}%",
                "golden_false_alarms": golden_false_alarms[cfg_name],
                "mean_runs_to_kill_killed": mean_rtk,
                "median_runs_to_kill_killed": median_rtk,
                "total_runs_executed": total_runs,
            }
        )
        cost_rows.append(
            {
                "config": cfg_name,
                "n_mutants": n_valid,
                "killed": killed_count,
                "kill_rate_pct": f"{kill_rate * 100:.2f}%",
                "golden_false_alarms": golden_false_alarms[cfg_name],
                "total_test_checks": total_runs,
                "total_workflow_executions": total_wf_execs,
                "total_executed_steps": total_steps,
                "total_save_ops": total_saves,
                "total_restore_ops": total_restores,
                "total_save_restore_ops": total_sr,
                "total_elapsed_ms": round(total_ms, 3),
                "mean_elapsed_ms_per_mutant": round(total_ms / n_valid, 3),
                "mean_rtk_killed": mean_rtk,
                "median_rtk_killed": median_rtk,
                "mean_rtk_penalized": mean_rtk_cens,
                "mean_wf_execs_per_check": round(total_wf_execs / denom_checks, 3),
                "mean_steps_per_check": round(total_steps / denom_checks, 3),
                "mean_save_restore_per_check": round(total_sr / denom_checks, 3),
            }
        )

    # Step 3b: Per-fault-class table
    by_class_rows: list[dict[str, Any]] = []
    for fc in FAULT_CLASSES:
        fc_mutants = [m for m in valid_mutants if m.fault_class == fc]
        if not fc_mutants:
            continue
        n_fc = len(fc_mutants)
        mr_k = sum(outcomes_by_cfg["MR"][m.mutant_id].killed for m in fc_mutants)
        b1_k = sum(outcomes_by_cfg["B1"][m.mutant_id].killed for m in fc_mutants)
        b2_k = sum(outcomes_by_cfg["B2"][m.mutant_id].killed for m in fc_mutants)
        b4_k = sum(outcomes_by_cfg["B4"][m.mutant_id].killed for m in fc_mutants)
        b5_k = sum(outcomes_by_cfg["B5"][m.mutant_id].killed for m in fc_mutants)
        by_class_rows.append(
            {
                "fault_class": fc,
                "n_mutants": n_fc,
                "mr_killed": mr_k,
                "mr_kill_rate": round(mr_k / n_fc, 4),
                "b1_killed": b1_k,
                "b1_kill_rate": round(b1_k / n_fc, 4),
                "b2_killed": b2_k,
                "b2_kill_rate": round(b2_k / n_fc, 4),
                "b4_killed": b4_k,
                "b4_kill_rate": round(b4_k / n_fc, 4),
                "b5_killed": b5_k,
                "b5_kill_rate": round(b5_k / n_fc, 4),
            }
        )

    # Step 4: Mutant x config matrix, unique-kill counts & field-level localization
    matrix_rows: list[dict[str, Any]] = []
    localization_rows: list[dict[str, Any]] = []
    unique_counts: dict[str, int] = {c: 0 for c in PRIMARY_CONFIGS}
    for m in valid_mutants:
        mid = m.mutant_id
        o_mr = outcomes_by_cfg["MR"][mid]
        o_b1 = outcomes_by_cfg["B1"][mid]
        o_b2 = outcomes_by_cfg["B2"][mid]
        o_b4 = outcomes_by_cfg["B4"][mid]
        o_b5 = outcomes_by_cfg["B5"][mid]
        killers = [
            c
            for c, o in (("MR", o_mr), ("B1", o_b1), ("B2", o_b2), ("B4", o_b4), ("B5", o_b5))
            if o.killed == 1
        ]
        unique_killer = killers[0] if len(killers) == 1 else ""
        if unique_killer:
            unique_counts[unique_killer] += 1
        matrix_rows.append(
            {
                "mutant_id": mid,
                "operator_id": m.operator_id,
                "workflow": m.workflow,
                "fault_class": m.fault_class,
                "MR_killed": o_mr.killed,
                "MR_runs_to_kill": o_mr.runs_to_kill,
                "MR_violated": o_mr.mr_violated,
                "MR_cut_k": o_mr.cut_k,
                "MR_cut_class": o_mr.cut_class,
                "MR_diff_fields": ";".join(o_mr.diff_fields),
                "B1_killed": o_b1.killed,
                "B1_runs_to_kill": o_b1.runs_to_kill,
                "B2_killed": o_b2.killed,
                "B2_runs_to_kill": o_b2.runs_to_kill,
                "B4_killed": o_b4.killed,
                "B4_runs_to_kill": o_b4.runs_to_kill,
                "B5_killed": o_b5.killed,
                "B5_runs_to_kill": o_b5.runs_to_kill,
                "uniquely_killed_by": unique_killer,
            }
        )

        expected_domain, domain_tokens = _EXPECTED_LOCALIZATION_SPEC[m.fault_class]
        localized = int(
            o_mr.killed == 1
            and any(
                df == tok or (tok.endswith(".") and df.startswith(tok))
                for df in o_mr.diff_fields
                for tok in domain_tokens
            )
        )
        localization_rows.append(
            {
                "mutant_id": mid,
                "operator_id": m.operator_id,
                "workflow": m.workflow,
                "fault_class": m.fault_class,
                "mr_violated": o_mr.mr_violated,
                "cut_k": o_mr.cut_k,
                "cut_class": o_mr.cut_class,
                "runs_to_kill": o_mr.runs_to_kill,
                "n_diff_fields": len(o_mr.diff_fields),
                "diff_fields": ";".join(o_mr.diff_fields),
                "expected_domain": expected_domain,
                "domain_localized": localized,
            }
        )
        if o_mr.killed == 1 and (len(o_mr.diff_fields) == 0 or localized != 1):
            raise AssertionError(
                f"E2 field-level localization failed for {mid} ({m.fault_class}): {o_mr.diff_fields}"
            )

    # Step 5: MR ablation table
    mr_killed_ids = {m.mutant_id for m in valid_mutants if outcomes_by_cfg["MR"][m.mutant_id].killed == 1}
    ablation_rows: list[dict[str, Any]] = []
    for cfg_name in ("MR", "MR_no_MR2", "MR_no_MR3", "MR_no_MR4", "MR_no_MR5", "B4"):
        killed_ids = [
            m.mutant_id for m in valid_mutants if outcomes_by_cfg[cfg_name][m.mutant_id].killed == 1
        ]
        lost_ids = [m.mutant_id for m in valid_mutants if m.mutant_id in mr_killed_ids and m.mutant_id not in set(killed_ids)]
        ablation_rows.append(
            {
                "config": cfg_name,
                "dropped_mr": ABLATION_DROPPED_MAP[cfg_name],
                "n_mutants": n_valid,
                "killed": len(killed_ids),
                "kill_rate": round(len(killed_ids) / n_valid, 4),
                "mutants_lost_vs_mr": len(lost_ids),
                "lost_mutant_ids": ";".join(lost_ids),
            }
        )

    # Step 6: Exact McNemar (binary paired kill_rate) + paired Wilcoxon (censored RTK) + Holm
    baselines = ("B1", "B2", "B4", "B5")
    mr_kill_vec = [int(outcomes_by_cfg["MR"][m.mutant_id].killed) for m in valid_mutants]
    mr_eff_vec = [
        -float(outcomes_by_cfg["MR"][m.mutant_id].runs_to_kill)
        if outcomes_by_cfg["MR"][m.mutant_id].killed == 1
        else -float(budget + 1)
        for m in valid_mutants
    ]

    stats_rows: list[dict[str, Any]] = []
    # Family A: paired binary kill_rate -> Exact McNemar + Newcombe 95% paired CI
    kr_pvals: list[float] = []
    kr_entries: list[dict[str, Any]] = []
    for b in baselines:
        base_vec = [int(outcomes_by_cfg[b][m.mutant_id].killed) for m in valid_mutants]
        mc_b, mc_c, mc_p = exact_mcnemar_test(mr_kill_vec, base_vec, alternative="two-sided")
        diff_kr, ci_lo, ci_hi = paired_proportion_diff_ci(mr_kill_vec, base_vec, confidence=0.95)
        w_stat, _ = wilcoxon_paired(mr_kill_vec, base_vec, alternative="two-sided")
        a12 = vargha_delaney_a12(mr_kill_vec, base_vec)
        kr_pvals.append(mc_p)
        kr_entries.append(
            {
                "comparison": f"MR vs {b}",
                "metric": "kill_rate",
                "test_method": "exact_mcnemar",
                "n_mutants": n_valid,
                "mr_mean": round(statistics.mean(mr_kill_vec), 4),
                "baseline_mean": round(statistics.mean(base_vec), 4),
                "diff_mean": round(diff_kr, 4),
                "ci_low": round(ci_lo, 4),
                "ci_high": round(ci_hi, 4),
                "mcnemar_b": mc_b,
                "mcnemar_c": mc_c,
                "wilcoxon_stat": round(w_stat, 4),
                "p_value": round(mc_p, 8) if (mc_p == 0.0 or mc_p >= 1e-6) else float(f"{mc_p:.6e}"),
                "a12": round(a12, 4),
                "threshold_a12": a12_threshold,
                "meets_a12_threshold": int(a12 >= a12_threshold),
            }
        )
    for entry, p_adj in zip(kr_entries, holm_step_down(kr_pvals)):
        entry["p_value_holm"] = round(p_adj, 8) if (p_adj == 0.0 or p_adj >= 1e-6) else float(f"{p_adj:.6e}")
        entry["significant_005"] = int(p_adj < 0.05)
        stats_rows.append(entry)

    # Family B: paired censored RTK (-RTK so higher is better) -> Wilcoxon + A12 + bootstrap CI
    rtk_pvals: list[float] = []
    rtk_entries: list[dict[str, Any]] = []
    for b_idx, b in enumerate(baselines):
        base_vec = [
            -float(outcomes_by_cfg[b][m.mutant_id].runs_to_kill)
            if outcomes_by_cfg[b][m.mutant_id].killed == 1
            else -float(budget + 1)
            for m in valid_mutants
        ]
        stat, p_val = wilcoxon_paired(mr_eff_vec, base_vec, alternative="two-sided")
        a12 = vargha_delaney_a12(mr_eff_vec, base_vec)
        diff_eff, ci_lo, ci_hi = paired_diff_bootstrap_ci(
            mr_eff_vec,
            base_vec,
            confidence=0.95,
            n_boot=5000,
            seed=base_seed + 2500 + b_idx,
        )
        rtk_pvals.append(p_val)
        rtk_entries.append(
            {
                "comparison": f"MR vs {b}",
                "metric": "runs_to_kill_penalized",
                "test_method": "wilcoxon_paired",
                "n_mutants": n_valid,
                "mr_mean": round(statistics.mean(mr_eff_vec), 4),
                "baseline_mean": round(statistics.mean(base_vec), 4),
                "diff_mean": round(diff_eff, 4),
                "ci_low": round(ci_lo, 4),
                "ci_high": round(ci_hi, 4),
                "mcnemar_b": "",
                "mcnemar_c": "",
                "wilcoxon_stat": round(stat, 4),
                "p_value": round(p_val, 8) if (p_val == 0.0 or p_val >= 1e-6) else float(f"{p_val:.6e}"),
                "a12": round(a12, 4),
                "threshold_a12": a12_threshold,
                "meets_a12_threshold": int(a12 >= a12_threshold),
            }
        )
    for entry, p_adj in zip(rtk_entries, holm_step_down(rtk_pvals)):
        entry["p_value_holm"] = round(p_adj, 8) if (p_adj == 0.0 or p_adj >= 1e-6) else float(f"{p_adj:.6e}")
        entry["significant_005"] = int(p_adj < 0.05)
        stats_rows.append(entry)

    # Persist all CSVs, plot, and idempotent runs.csv rows
    rewrite_runs_csv_for_exp(runs_out_path, "E2", e2_records)

    _write_csv(
        tables_dir / "e2_overall.csv",
        E2_OVERALL_COLUMNS,
        [[r[c] for c in E2_OVERALL_COLUMNS] for r in overall_rows],
    )
    _write_csv(
        tables_dir / "e2_cost_comparison.csv",
        E2_COST_COLUMNS,
        [[r[c] for c in E2_COST_COLUMNS] for r in cost_rows],
    )
    _write_csv(
        tables_dir / "e2_by_class.csv",
        E2_BY_CLASS_COLUMNS,
        [[r[c] for c in E2_BY_CLASS_COLUMNS] for r in by_class_rows],
    )
    _write_csv(
        tables_dir / "e2_kill_matrix.csv",
        E2_MATRIX_COLUMNS,
        [[r[c] for c in E2_MATRIX_COLUMNS] for r in matrix_rows],
    )
    _write_csv(
        tables_dir / "e2_localization.csv",
        E2_LOCALIZATION_COLUMNS,
        [[r[c] for c in E2_LOCALIZATION_COLUMNS] for r in localization_rows],
    )
    _write_csv(
        tables_dir / "e2_mr_ablation.csv",
        E2_ABLATION_COLUMNS,
        [[r[c] for c in E2_ABLATION_COLUMNS] for r in ablation_rows],
    )
    _write_csv(
        tables_dir / "e2_stats.csv",
        E2_STATS_COLUMNS,
        [[r[c] for c in E2_STATS_COLUMNS] for r in stats_rows],
    )

    plot_e2_kill_by_class(
        by_class_rows=by_class_rows,
        out_pdf=figs_dir / "e2_kill_by_class.pdf",
        out_png=figs_dir / "e2_kill_by_class.png",
    )

    return {
        "n_total_mutants": len(manifest_rows),
        "n_valid_mutants": n_valid,
        "n_equivalent_removed": len(manifest_rows) - n_valid,
        "n_records": len(e2_records),
        "overall_rows": overall_rows,
        "cost_rows": cost_rows,
        "by_class_rows": by_class_rows,
        "matrix_rows": matrix_rows,
        "localization_rows": localization_rows,
        "ablation_rows": ablation_rows,
        "stats_rows": stats_rows,
        "unique_counts": unique_counts,
    }


def _print_summary(result: dict[str, Any], runs_out_path: Path, tables_dir: Path, figs_dir: Path) -> None:
    print(
        f"[E2] Screened {result['n_total_mutants']} mutants -> "
        f"{result['n_valid_mutants']} valid, {result['n_equivalent_removed']} equivalent removed "
        f"({result['n_records']} run records -> {runs_out_path})"
    )
    print("-" * 100)
    print(f"{'Config':<8} {'Mutants':>7} {'Killed':>7} {'KillRate':>9} {'FalseAlarms':>12} {'MeanRTK':>8} {'MedRTK':>8}")
    print("-" * 100)
    for r in result["overall_rows"]:
        print(
            f"{r['config']:<8} {r['n_mutants']:>7} {r['killed']:>7} {r['kill_rate_pct']:>9} "
            f"{r['golden_false_alarms']:>12} {r['mean_runs_to_kill_killed']:>8.2f} {r['median_runs_to_kill_killed']:>8.2f}"
        )
    print("-" * 100)
    print(f"[E2] Unique kills among (MR, B1, B2, B4): {result['unique_counts']}")
    print("[E2] MR Ablation:")
    for r in result["ablation_rows"]:
        print(
            f"  - {r['config']:<10} (drop={r['dropped_mr']:<11}): "
            f"{r['killed']}/{r['n_mutants']} ({r['kill_rate']:.4f}), lost={r['mutants_lost_vs_mr']} [{r['lost_mutant_ids']}]"
        )
    print("[E2] Statistical Tests (Holm-adjusted):")
    for r in result["stats_rows"]:
        print(
            f"  - {r['comparison']:<10} [{r['metric']}]: "
            f"A12={r['a12']:.4f} (meets>={r['threshold_a12']}? {bool(r['meets_a12_threshold'])}), "
            f"p_raw={r['p_value']:.6g}, p_holm={r['p_value_holm']:.6g}"
        )
    loc_ok = sum(r["domain_localized"] for r in result["localization_rows"])
    print(f"[E2] Field-level Localization: {loc_ok}/{len(result['localization_rows'])} domain-localized")
    print(f"[E2] Outputs -> {tables_dir}/e2_*.csv & {figs_dir}/e2_kill_by_class.pdf")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Experiment E2 (RQ2: MR suite vs B1, B2, B4).")
    parser.add_argument("--config", type=Path, default=Path("configs/default.yaml"))
    parser.add_argument("--out", type=Path, default=Path("data/runs.csv"))
    parser.add_argument("--tables-dir", type=Path, default=Path("tables"))
    parser.add_argument("--figs-dir", type=Path, default=Path("figs"))
    args = parser.parse_args()

    result = run_e2(args.config, args.out, args.tables_dir, args.figs_dir)
    _print_summary(result, args.out, args.tables_dir, args.figs_dir)


if __name__ == "__main__":
    main()
