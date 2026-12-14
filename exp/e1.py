"""Experiment E1 (RQ1): Boundary-state sufficiency, idempotence, orthogonal MR1/MR3/MR4/MR5
ablation (-I/-D/-P/-R), structural vs. buffered snapshot size ratios, and minimal counterexamples.
"""

from __future__ import annotations

import argparse
from collections import defaultdict
import csv
from dataclasses import dataclass
from pathlib import Path
import time
from typing import Any

import yaml

from exp.schema import (
    RUNS_CSV_COLUMNS,
    RunRecord,
    init_runs_csv,
    validate_runs_csv_header,
)
from gen.cuts import get_valid_cuts, validate_cuts_against_config
from gen.inputs import generate_inputs
from mr.relations import (
    CheckResult,
    check_idempotence,
    check_mr1,
    check_mr3,
    check_mr4,
    check_mr5,
)
from sut.base import CONFIG_TO_FLAGS, FAULT_CLASS_BY_CONFIG

WORKFLOWS: tuple[str, ...] = ("A", "B")
STEP1_AND_3_CONFIGS: tuple[str, ...] = ("full", "-I", "-D", "-P", "-R")

E1_TABLE_COLUMNS: tuple[str, ...] = (
    "workflow",
    "config",
    "n_cuts",
    "mr1_violations",
    "mr3_violations",
    "mr4_violations",
    "mr5_violations",
    "total_suite_violations",
    "suite_violation_rate",
    "expected_fault_class",
    "observed_fault_class",
    "diff_fields_observed",
    "mean_bk_bytes",
    "mean_structural_bytes",
    "mean_structural_ratio",
    "mean_save_all_bytes",
    "mean_buffered_ratio",
    "note",
)

E1_BY_CUT_COLUMNS: tuple[str, ...] = (
    "workflow",
    "cut_class",
    "n_cuts",
    "mean_bk_bytes",
    "mean_structural_bytes",
    "mean_structural_ratio",
    "mean_save_all_bytes",
    "mean_buffered_ratio",
)

E1_CEX_COLUMNS: tuple[str, ...] = (
    "property",
    "workflow",
    "input_idx",
    "cut_k",
    "cut_class",
    "ablation",
    "target_mr",
    "full_violated",
    "ablated_violated",
    "diff_fields",
    "explanation",
)


@dataclass(frozen=True)
class CounterexampleSpec:
    """Minimal counterexample definition for a core sufficiency property."""

    prop_by_workflow: dict[str, str]
    ablation: str
    target_mr: str
    explanation_by_workflow: dict[str, str]


_COUNTEREXAMPLE_SPECS: tuple[CounterexampleSpec, ...] = (
    CounterexampleSpec(
        prop_by_workflow={"A": "Identity", "B": "Identity"},
        ablation="-I",
        target_mr="MR3",
        explanation_by_workflow={
            "A": "Omitting (I) omits ownership check on restore, allowing another user/device to resume the session.",
            "B": "Omitting (I) omits ownership check on restore, allowing another user/device to hijack the order session.",
        },
    ),
    CounterexampleSpec(
        prop_by_workflow={"A": "Data Dependence", "B": "Connectivity"},
        ablation="-D",
        target_mr="MR1",
        explanation_by_workflow={
            "A": "Omitting (D) drops personal fields and attachment file_hash across cut k=3, breaking final record data integrity.",
            "B": "Omitting (D) drops customer_id, warehouse_id, and order line items across cut k=2, breaking order-to-ledger connectivity.",
        },
    ),
    CounterexampleSpec(
        prop_by_workflow={"A": "Control Dependency", "B": "Step Dependency"},
        ablation="-P",
        target_mr="MR1",
        explanation_by_workflow={
            "A": "Omitting (P) resets current_step and branch flag has_dependents at cut k=1, causing wrong step/branch continuation.",
            "B": "Omitting (P) resets current_step pointer at cut k=1, failing to reach order confirmation step 4.",
        },
    ),
    CounterexampleSpec(
        prop_by_workflow={"A": "Multiplicity", "B": "Multiplicity"},
        ablation="-R",
        target_mr="MR4",
        explanation_by_workflow={
            "A": "Omitting (R) drops op_id and committed receipt at post-commit cut k=5, causing duplicate submission on replay.",
            "B": "Omitting (R) drops op_id and committed receipt at post-commit cut k=3, causing duplicate SQLite ledger debit on replay.",
        },
    ),
)


def _load_config(config_path: Path) -> dict[str, Any]:
    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")
    with config_path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle)
    if not isinstance(data, dict):
        raise ValueError(f"Invalid YAML structure in {config_path}")
    return data


def _infer_observed_fault_class(
    config: str,
    diff_fields: set[str],
    mr1_viol: int,
    mr3_viol: int,
    mr4_viol: int,
    mr5_viol: int = 0,
) -> str:
    total = mr1_viol + mr3_viol + mr4_viol + mr5_viol
    if total == 0:
        return "none"
    if config == "-I" and ("cross_user_restore_allowed" in diff_fields or "owner" in diff_fields):
        return "identity_loss"
    if config == "-R" and mr4_viol > 0:
        return "duplicate_effect"
    if config == "-P" and any(f in diff_fields for f in ("current_step", "unordered_tags", "confirmed", "final_record", "final_order")):
        return "step_error"
    if config == "-D" and (
        any(f.startswith("personal_info") for f in diff_fields)
        or any(
            f in diff_fields
            for f in (
                "dependents",
                "file_hash",
                "attachment_name",
                "customer_id",
                "warehouse_id",
                "items",
                "total_amount",
            )
        )
    ):
        return "data_loss"
    return FAULT_CLASS_BY_CONFIG.get(config, "unknown")


def _select_counterexample_case(
    workflow_id: str,
    inputs: list[dict[str, Any]],
    prop_label: str,
) -> tuple[int, dict[str, Any], int, str]:
    """Pick the minimal valid (input_idx, input_data, cut_k, cut_class) for ``prop_label``."""
    if workflow_id == "A":
        if prop_label == "Control Dependency":
            for idx, inp in enumerate(inputs):
                if inp.get("has_dependents", False):
                    cuts = {c.cut_k: c.cut_class for c in get_valid_cuts("A", inp)}
                    return idx, inp, 1, cuts[1]
        idx, inp = 0, inputs[0]
        cuts = {c.cut_k: c.cut_class for c in get_valid_cuts("A", inp)}
        target_k = {"Identity": 1, "Data Dependence": 3, "Multiplicity": 5}[prop_label]
        return idx, inp, target_k, cuts[target_k]

    if workflow_id == "B":
        idx, inp = 0, inputs[0]
        cuts = {c.cut_k: c.cut_class for c in get_valid_cuts("B", inp)}
        target_k = {"Identity": 1, "Step Dependency": 1, "Connectivity": 2, "Multiplicity": 3}[prop_label]
        return idx, inp, target_k, cuts[target_k]

    raise ValueError(f"Unsupported workflow_id: {workflow_id!r}")


def _run_mr_for_counterexample(
    target_mr: str,
    workflow_id: str,
    input_data: dict[str, Any],
    cut_k: int,
    flags: tuple[bool, bool, bool, bool],
    norm_level: str,
    clock_seed: int,
) -> CheckResult:
    if target_mr == "MR1":
        return check_mr1(workflow_id, input_data, cut_k, flags=flags, norm_level=norm_level, clock_seed=clock_seed)
    if target_mr == "MR3":
        return check_mr3(workflow_id, input_data, cut_k, flags=flags, norm_level=norm_level, clock_seed=clock_seed)
    if target_mr == "MR4":
        return check_mr4(workflow_id, input_data, cut_k, flags=flags, norm_level=norm_level, clock_seed=clock_seed)
    raise ValueError(f"Unsupported counterexample target MR: {target_mr!r}")


def _rewrite_runs_csv_for_e1(out_path: Path, e1_records: list[RunRecord]) -> None:
    """Idempotently replace all ``exp == 'E1'`` rows in ``out_path`` while preserving other experiments."""
    init_runs_csv(out_path, overwrite=False)
    validate_runs_csv_header(out_path)

    preserved_rows: list[list[str]] = []
    with out_path.open("r", newline="", encoding="utf-8") as handle:
        reader = csv.reader(handle)
        header = next(reader)
        if tuple(header) != RUNS_CSV_COLUMNS:
            raise ValueError(f"Unexpected header in {out_path}: {header}")
        for row in reader:
            if row and row[0] != "E1":
                preserved_rows.append(row)

    with out_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(RUNS_CSV_COLUMNS)
        writer.writerows(preserved_rows)
        for rec in e1_records:
            writer.writerow(rec.to_row())

    validate_runs_csv_header(out_path)


def _write_csv(path: Path, columns: tuple[str, ...], rows: list[list[Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(columns)
        writer.writerows(rows)


def run_e1(
    config_path: Path,
    runs_out_path: Path,
    tables_dir: Path,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]], int]:
    """Execute the complete 5-step E1 benchmark and write outputs."""
    cfg = _load_config(config_path)
    validate_cuts_against_config(cfg)
    base_seed = int(cfg["base_seed"])
    n_inputs = int(cfg["e1_random_inputs_per_workflow"])
    norm_level = str(cfg.get("default_norm_level", "N3"))
    noise_level = str(cfg.get("default_noise_level", "Z0"))

    e1_records: list[RunRecord] = []
    summary_rows: list[dict[str, Any]] = []
    by_cut_rows: list[dict[str, Any]] = []
    cex_rows: list[dict[str, Any]] = []

    for wf_idx, workflow_id in enumerate(WORKFLOWS):
        wf_seed = base_seed + wf_idx * 100
        inputs = generate_inputs(workflow_id, n_inputs, seed=wf_seed)
        cut_class_stats: dict[str, list[tuple[int, int, int]]] = defaultdict(list)

        # Steps 1, 3, and 4: full + ablations (-I, -D, -P, -R) across orthogonal MR1, MR3, MR4, MR5
        for cfg_name in STEP1_AND_3_CONFIGS:
            flags = CONFIG_TO_FLAGS[cfg_name]
            n_cuts = 0
            mr1_viol = 0
            mr3_viol = 0
            mr4_viol = 0
            mr5_viol = 0
            suite_viol = 0

            bk_sizes: list[int] = []
            struct_sizes: list[int] = []
            save_all_sizes: list[int] = []
            struct_ratios: list[float] = []
            buffered_ratios: list[float] = []
            diff_fields_set: set[str] = set()

            for inp_idx, inp in enumerate(inputs):
                cuts = get_valid_cuts(workflow_id, inp)
                for cp in cuts:
                    clock_seed = wf_seed + inp_idx * 10 + cp.cut_k
                    n_cuts += 1

                    cut_any_viol = 0
                    for mr_name, checker in (
                        ("MR1", check_mr1),
                        ("MR3", check_mr3),
                        ("MR4", check_mr4),
                        ("MR5", check_mr5),
                    ):
                        t0 = time.perf_counter()
                        res = checker(
                            workflow_id=workflow_id,
                            input_data=inp,
                            cut_k=cp.cut_k,
                            flags=flags,
                            norm_level=norm_level,
                            clock_seed=clock_seed,
                        )
                        elapsed_ms = (time.perf_counter() - t0) * 1000.0

                        if mr_name == "MR1":
                            mr1_viol += res.killed
                            bk_sizes.append(res.bk_bytes)
                            struct_sizes.append(res.structural_bytes)
                            save_all_sizes.append(res.save_all_bytes)
                            struct_ratios.append(res.bk_bytes / res.structural_bytes)
                            buffered_ratios.append(res.bk_bytes / res.save_all_bytes)
                            if cfg_name == "full":
                                cut_class_stats[cp.cut_class].append(
                                    (res.bk_bytes, res.structural_bytes, res.save_all_bytes)
                                )
                        elif mr_name == "MR3":
                            mr3_viol += res.killed
                        elif mr_name == "MR4":
                            mr4_viol += res.killed
                        elif mr_name == "MR5":
                            mr5_viol += res.killed

                        cut_any_viol = max(cut_any_viol, res.killed)
                        diff_fields_set.update(res.diff_fields)

                        e1_records.append(
                            RunRecord(
                                exp="E1",
                                workflow=workflow_id,
                                mutant_id="",
                                config=cfg_name,
                                strategy="exhaustive",
                                seed=wf_seed,
                                schedule_id=f"e1_{workflow_id}_{cfg_name}_{mr_name.lower()}_in{inp_idx}_k{cp.cut_k}",
                                cut_k=str(cp.cut_k),
                                cut_class=cp.cut_class,
                                n_interrupts=1,
                                killed=res.killed,
                                mr_violated=res.mr_violated,
                                diff_fields=";".join(res.diff_fields),
                                runs_to_kill=1 if res.killed else 0,
                                time_ms=elapsed_ms,
                                norm_level=norm_level,
                                noise_level=noise_level,
                            )
                        )
                    suite_viol += cut_any_viol

            mean_bk = round(sum(bk_sizes) / len(bk_sizes), 2)
            mean_struct = round(sum(struct_sizes) / len(struct_sizes), 2)
            mean_all = round(sum(save_all_sizes) / len(save_all_sizes), 2)
            mean_struct_ratio = round(sum(struct_ratios) / len(struct_ratios), 4)
            mean_buf_ratio = round(sum(buffered_ratios) / len(buffered_ratios), 4)
            expected_fc = FAULT_CLASS_BY_CONFIG[cfg_name]
            observed_fc = _infer_observed_fault_class(
                cfg_name, diff_fields_set, mr1_viol, mr3_viol, mr4_viol, mr5_viol
            )
            note = (
                "Baseline sufficient boundary B_full (0 violations on MR1, MR3, MR4, MR5)"
                if cfg_name == "full"
                else f"Ablating {cfg_name.lstrip('-')} triggers {observed_fc}"
            )
            summary_rows.append(
                {
                    "workflow": workflow_id,
                    "config": cfg_name,
                    "n_cuts": n_cuts,
                    "mr1_violations": mr1_viol,
                    "mr3_violations": mr3_viol,
                    "mr4_violations": mr4_viol,
                    "mr5_violations": mr5_viol,
                    "total_suite_violations": suite_viol,
                    "suite_violation_rate": round(suite_viol / n_cuts, 4),
                    "expected_fault_class": expected_fc,
                    "observed_fault_class": observed_fc,
                    "diff_fields_observed": ";".join(sorted(diff_fields_set)),
                    "mean_bk_bytes": mean_bk,
                    "mean_structural_bytes": mean_struct,
                    "mean_structural_ratio": mean_struct_ratio,
                    "mean_save_all_bytes": mean_all,
                    "mean_buffered_ratio": mean_buf_ratio,
                    "note": note,
                }
            )

        # Per-cut-class breakdown for B_full (Step 4 transparency)
        ordered_classes = ("start", "middle", "pre-effect", "post-commit")
        for cut_cls in ordered_classes:
            entries = cut_class_stats.get(cut_cls, [])
            if not entries:
                continue
            bks = [e[0] for e in entries]
            structs = [e[1] for e in entries]
            alls = [e[2] for e in entries]
            by_cut_rows.append(
                {
                    "workflow": workflow_id,
                    "cut_class": cut_cls,
                    "n_cuts": len(entries),
                    "mean_bk_bytes": round(sum(bks) / len(bks), 2),
                    "mean_structural_bytes": round(sum(structs) / len(structs), 2),
                    "mean_structural_ratio": round(sum(b / s for b, s in zip(bks, structs)) / len(entries), 4),
                    "mean_save_all_bytes": round(sum(alls) / len(alls), 2),
                    "mean_buffered_ratio": round(sum(b / a for b, a in zip(bks, alls)) / len(entries), 4),
                }
            )

        # Step 2: Idempotence lemma (Restore o Save repeated twice)
        idem_cuts = 0
        idem_viol = 0
        idem_bk_sizes: list[int] = []
        idem_struct_sizes: list[int] = []
        idem_all_sizes: list[int] = []
        idem_struct_ratios: list[float] = []
        idem_buf_ratios: list[float] = []
        idem_diffs: set[str] = set()
        for inp_idx, inp in enumerate(inputs):
            for cp in get_valid_cuts(workflow_id, inp):
                clock_seed = wf_seed + inp_idx * 10 + cp.cut_k
                t0 = time.perf_counter()
                res = check_idempotence(
                    workflow_id=workflow_id,
                    input_data=inp,
                    cut_k=cp.cut_k,
                    norm_level=norm_level,
                    clock_seed=clock_seed,
                )
                elapsed_ms = (time.perf_counter() - t0) * 1000.0

                idem_cuts += 1
                idem_viol += res.killed
                idem_bk_sizes.append(res.bk_bytes)
                idem_struct_sizes.append(res.structural_bytes)
                idem_all_sizes.append(res.save_all_bytes)
                idem_struct_ratios.append(res.bk_bytes / res.structural_bytes)
                idem_buf_ratios.append(res.bk_bytes / res.save_all_bytes)
                idem_diffs.update(res.diff_fields)

                e1_records.append(
                    RunRecord(
                        exp="E1",
                        workflow=workflow_id,
                        mutant_id="",
                        config="idempotence",
                        strategy="exhaustive",
                        seed=wf_seed,
                        schedule_id=f"e1_{workflow_id}_idempotence_in{inp_idx}_k{cp.cut_k}",
                        cut_k=str(cp.cut_k),
                        cut_class=cp.cut_class,
                        n_interrupts=2,
                        killed=res.killed,
                        mr_violated=res.mr_violated,
                        diff_fields=";".join(res.diff_fields),
                        runs_to_kill=1 if res.killed else 0,
                        time_ms=elapsed_ms,
                        norm_level=norm_level,
                        noise_level=noise_level,
                    )
                )

        summary_rows.append(
            {
                "workflow": workflow_id,
                "config": "idempotence",
                "n_cuts": idem_cuts,
                "mr1_violations": idem_viol,
                "mr3_violations": 0,
                "mr4_violations": 0,
                "mr5_violations": 0,
                "total_suite_violations": idem_viol,
                "suite_violation_rate": round(idem_viol / idem_cuts, 4),
                "expected_fault_class": "none",
                "observed_fault_class": "none" if idem_viol == 0 else "idempotence_violation",
                "diff_fields_observed": ";".join(sorted(idem_diffs)),
                "mean_bk_bytes": round(sum(idem_bk_sizes) / len(idem_bk_sizes), 2),
                "mean_structural_bytes": round(sum(idem_struct_sizes) / len(idem_struct_sizes), 2),
                "mean_structural_ratio": round(sum(idem_struct_ratios) / len(idem_struct_ratios), 4),
                "mean_save_all_bytes": round(sum(idem_all_sizes) / len(idem_all_sizes), 2),
                "mean_buffered_ratio": round(sum(idem_buf_ratios) / len(idem_buf_ratios), 4),
                "note": "Restore o Save repeated twice preserves (I,D,P,R) and Obs (MR2 prerequisite)",
            }
        )

        # Step 5: 4 Minimal Counterexamples per workflow
        for spec in _COUNTEREXAMPLE_SPECS:
            prop_label = spec.prop_by_workflow[workflow_id]
            inp_idx, inp, cut_k, cut_class = _select_counterexample_case(workflow_id, inputs, prop_label)
            clock_seed = wf_seed + inp_idx * 10 + cut_k

            t0_full = time.perf_counter()
            res_full = _run_mr_for_counterexample(
                spec.target_mr, workflow_id, inp, cut_k, CONFIG_TO_FLAGS["full"], norm_level, clock_seed
            )
            ms_full = (time.perf_counter() - t0_full) * 1000.0

            t0_abl = time.perf_counter()
            res_abl = _run_mr_for_counterexample(
                spec.target_mr, workflow_id, inp, cut_k, CONFIG_TO_FLAGS[spec.ablation], norm_level, clock_seed
            )
            ms_abl = (time.perf_counter() - t0_abl) * 1000.0

            prop_slug = prop_label.lower().replace(" ", "_")
            e1_records.append(
                RunRecord(
                    exp="E1",
                    workflow=workflow_id,
                    mutant_id="",
                    config=f"cex_{prop_slug}_full",
                    strategy="exhaustive",
                    seed=wf_seed,
                    schedule_id=f"e1_{workflow_id}_cex_{prop_slug}_full_in{inp_idx}_k{cut_k}",
                    cut_k=str(cut_k),
                    cut_class=cut_class,
                    n_interrupts=1,
                    killed=res_full.killed,
                    mr_violated=res_full.mr_violated,
                    diff_fields=";".join(res_full.diff_fields),
                    runs_to_kill=1 if res_full.killed else 0,
                    time_ms=ms_full,
                    norm_level=norm_level,
                    noise_level=noise_level,
                )
            )
            e1_records.append(
                RunRecord(
                    exp="E1",
                    workflow=workflow_id,
                    mutant_id="",
                    config=f"cex_{prop_slug}_{spec.ablation}",
                    strategy="exhaustive",
                    seed=wf_seed,
                    schedule_id=f"e1_{workflow_id}_cex_{prop_slug}_abl_in{inp_idx}_k{cut_k}",
                    cut_k=str(cut_k),
                    cut_class=cut_class,
                    n_interrupts=1,
                    killed=res_abl.killed,
                    mr_violated=res_abl.mr_violated,
                    diff_fields=";".join(res_abl.diff_fields),
                    runs_to_kill=1 if res_abl.killed else 0,
                    time_ms=ms_abl,
                    norm_level=norm_level,
                    noise_level=noise_level,
                )
            )

            cex_rows.append(
                {
                    "property": prop_label,
                    "workflow": workflow_id,
                    "input_idx": inp_idx,
                    "cut_k": cut_k,
                    "cut_class": cut_class,
                    "ablation": spec.ablation,
                    "target_mr": spec.target_mr,
                    "full_violated": res_full.killed,
                    "ablated_violated": res_abl.killed,
                    "diff_fields": ";".join(res_abl.diff_fields),
                    "explanation": spec.explanation_by_workflow[workflow_id],
                }
            )

    _rewrite_runs_csv_for_e1(runs_out_path, e1_records)

    _write_csv(
        tables_dir / "e1.csv",
        E1_TABLE_COLUMNS,
        [[row[col] for col in E1_TABLE_COLUMNS] for row in summary_rows],
    )
    _write_csv(
        tables_dir / "e1_snapshot_by_cut.csv",
        E1_BY_CUT_COLUMNS,
        [[row[col] for col in E1_BY_CUT_COLUMNS] for row in by_cut_rows],
    )
    _write_csv(
        tables_dir / "e1_counterexamples.csv",
        E1_CEX_COLUMNS,
        [[row[col] for col in E1_CEX_COLUMNS] for row in cex_rows],
    )

    _assert_e1_acceptance(summary_rows, cex_rows)
    return summary_rows, by_cut_rows, cex_rows, len(e1_records)


def _assert_e1_acceptance(
    summary_rows: list[dict[str, Any]],
    cex_rows: list[dict[str, Any]],
) -> None:
    """Enforce strict E1 completion and MR-orthogonality criteria."""
    for wf in WORKFLOWS:
        full_row = next(r for r in summary_rows if r["workflow"] == wf and r["config"] == "full")
        idem_row = next(r for r in summary_rows if r["workflow"] == wf and r["config"] == "idempotence")
        if full_row["total_suite_violations"] != 0:
            raise AssertionError(f"E1 failed: B_full had violations on workflow {wf}: {full_row}")
        if idem_row["total_suite_violations"] != 0:
            raise AssertionError(f"E1 failed: idempotence had violations on workflow {wf}: {idem_row}")
        if not (0.0 < full_row["mean_structural_ratio"] < 1.0):
            raise AssertionError(f"Invalid structural ratio for {wf}: {full_row['mean_structural_ratio']}")
        if not (0.0 < full_row["mean_buffered_ratio"] <= full_row["mean_structural_ratio"]):
            raise AssertionError(f"Invalid buffered ratio for {wf}: {full_row['mean_buffered_ratio']}")

        if full_row["mr5_violations"] != 0:
            raise AssertionError(f"E1 failed: B_full had MR5 violations on workflow {wf}: {full_row}")

        i_row = next(r for r in summary_rows if r["workflow"] == wf and r["config"] == "-I")
        d_row = next(r for r in summary_rows if r["workflow"] == wf and r["config"] == "-D")
        p_row = next(r for r in summary_rows if r["workflow"] == wf and r["config"] == "-P")
        r_row = next(r for r in summary_rows if r["workflow"] == wf and r["config"] == "-R")

        if i_row["mr1_violations"] != 0 or i_row["mr5_violations"] != 0 or i_row["mr3_violations"] != i_row["n_cuts"]:
            raise AssertionError(f"E1 orthogonality failed for -I on {wf}: {i_row}")
        if "cross_user_restore_allowed" not in i_row["diff_fields_observed"]:
            raise AssertionError(f"E1 -I missing cross_user_restore_allowed on {wf}: {i_row}")

        if d_row["mr1_violations"] <= 0:
            raise AssertionError(f"E1 failed: -D produced 0 MR1 violations on {wf}")
        if p_row["mr1_violations"] <= 0:
            raise AssertionError(f"E1 failed: -P produced 0 MR1 violations on {wf}")

        if r_row["mr1_violations"] != 0 or r_row["mr3_violations"] != 0 or r_row["mr5_violations"] != 0 or r_row["mr4_violations"] != 5:
            raise AssertionError(f"E1 orthogonality failed for -R on {wf}: {r_row}")

    for cex in cex_rows:
        if cex["full_violated"] != 0 or cex["ablated_violated"] != 1:
            raise AssertionError(
                f"E1 counterexample failed for {cex['property']} ({cex['workflow']}): "
                f"full={cex['full_violated']}, ablated={cex['ablated_violated']}"
            )


def _print_summary(
    summary_rows: list[dict[str, Any]],
    by_cut_rows: list[dict[str, Any]],
    cex_rows: list[dict[str, Any]],
    n_records: int,
    runs_out_path: Path,
    tables_dir: Path,
) -> None:
    print(f"[E1] Completed {n_records} run records -> {runs_out_path}")
    print(f"[E1] Summary table -> {tables_dir / 'e1.csv'}")
    print("-" * 129)
    print(
        f"{'WF':<3} {'Config':<12} {'Cuts':>4} {'MR1':>4} {'MR3':>4} {'MR4':>4} {'MR5':>4} {'Suite':>6} "
        f"{'Observed Class':<18} {'Bk(B)':>7} {'Struct(B)':>9} {'RatioS':>7} {'Buf(B)':>8} {'RatioB':>7}"
    )
    print("-" * 129)
    for row in summary_rows:
        print(
            f"{row['workflow']:<3} {row['config']:<12} {row['n_cuts']:>4} "
            f"{row['mr1_violations']:>4} {row['mr3_violations']:>4} {row['mr4_violations']:>4} "
            f"{row['mr5_violations']:>4} "
            f"{row['total_suite_violations']:>6} {row['observed_fault_class']:<18} "
            f"{row['mean_bk_bytes']:>7.1f} {row['mean_structural_bytes']:>9.1f} {row['mean_structural_ratio']:>7.4f} "
            f"{row['mean_save_all_bytes']:>8.1f} {row['mean_buffered_ratio']:>7.4f}"
        )
    print("-" * 129)
    print(f"[E1] B_full Snapshot Ratios by Cut Class -> {tables_dir / 'e1_snapshot_by_cut.csv'}")
    for r in by_cut_rows:
        print(
            f"  - WF={r['workflow']} class={r['cut_class']:<11} n={r['n_cuts']:>2} | "
            f"Bk={r['mean_bk_bytes']:>6.1f}B | Struct={r['mean_structural_bytes']:>6.1f}B ({r['mean_structural_ratio']:.4f}) | "
            f"Buf={r['mean_save_all_bytes']:>7.1f}B ({r['mean_buffered_ratio']:.4f})"
        )
    print(f"[E1] Minimal Counterexamples ({len(cex_rows)} checks) -> {tables_dir / 'e1_counterexamples.csv'}")
    for cex in cex_rows:
        print(
            f"  - {cex['property']:<18} | WF={cex['workflow']} cut={cex['cut_k']} ({cex['cut_class']}) "
            f"| {cex['ablation']} caught by {cex['target_mr']} "
            f"[full={cex['full_violated']}, abl={cex['ablated_violated']}] diffs={cex['diff_fields']}"
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Experiment E1 (RQ1: Boundary-state sufficiency).")
    parser.add_argument(
        "--config",
        type=Path,
        default=Path("configs/default.yaml"),
        help="Path to experiment YAML configuration.",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("data/runs.csv"),
        help="Path to output runs.csv file.",
    )
    parser.add_argument(
        "--tables-dir",
        type=Path,
        default=Path("tables"),
        help="Directory for E1 summary CSV tables.",
    )
    args = parser.parse_args()

    summary_rows, by_cut_rows, cex_rows, n_records = run_e1(args.config, args.out, args.tables_dir)
    _print_summary(summary_rows, by_cut_rows, cex_rows, n_records, args.out, args.tables_dir)


if __name__ == "__main__":
    main()
