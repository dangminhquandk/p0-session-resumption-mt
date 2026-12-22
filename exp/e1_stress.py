"""120-round rotating stress-test and invariant-audit harness for Experiment E1."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
import statistics
import time
from typing import Any

import yaml

from gen.cuts import (
    execute_prefix_steps,
    get_step_payload,
    get_valid_cuts,
    steps_for_input,
    validate_cuts_against_config,
)
from gen.inputs import generate_inputs
from mr.normalize import diff_normalized_obs, normalize_obs
from mr.relations import (
    check_idempotence,
    check_mr1,
    check_mr2,
    check_mr3,
    check_mr4,
    check_mr5,
    is_mr5_applicable,
    run_continuous,
)
from sut import create_backend, create_session
from sut.base import CONFIG_TO_FLAGS, BoundaryFlags, WorkflowSUT
from sut.clock import FakeClock

STRESS_CSV_COLUMNS: tuple[str, ...] = (
    "round_idx",
    "seed",
    "checks_run",
    "bugs_found",
    "a_struct_ratio",
    "a_buf_ratio",
    "b_struct_ratio",
    "b_buf_ratio",
    "duration_ms",
)


def _all_boundary_subsets() -> list[BoundaryFlags]:
    """Return all 15 proper non-full subsets of (I, D, P, R)."""
    subsets: list[BoundaryFlags] = []
    for mask in range(15):  # 0..14 excludes 15 == (True, True, True, True)
        subsets.append(
            (
                bool(mask & 8),
                bool(mask & 4),
                bool(mask & 2),
                bool(mask & 1),
            )
        )
    return subsets


def _check_idempotence_3x(workflow_id: str, input_data: dict[str, Any], cut_k: int, clock_seed: int) -> list[str]:
    """Verify 3x repeated Save -> Restore preserves boundary state and final Obs == W(x)."""
    obs_w, m = run_continuous(workflow_id, input_data, clock_seed=clock_seed)
    clock = FakeClock()
    clock.advance(clock_seed % 86400)
    backend = create_backend(workflow_id, input_data, clock)
    try:
        uid = input_data["user_id"]
        did = input_data["device_id"]
        s0 = create_session(workflow_id, backend, clock, uid, did, 0)
        j = execute_prefix_steps(s0, input_data, cut_k)
        snaps = [s0.save(cut_k)]
        curr = s0
        for seq in range(1, 4):
            nxt = create_session(workflow_id, backend, clock, uid, did, seq)
            if not nxt.restore(snaps[-1], uid, did):
                return [f"restore_rejected_step_{seq}"]
            snaps.append(nxt.save(cut_k))
            curr = nxt

        for _ in range(m - j):
            ns = curr.get_next_step()
            if ns is None:
                break
            payload = get_step_payload(input_data, ns)
            if payload is None:
                return [f"invalid_next_step_{ns}"]
            curr.run_step(ns, payload)
        curr.finalize_resumed_session()

        diffs: list[str] = []
        for idx in range(1, len(snaps)):
            if snaps[idx] != snaps[0]:
                diffs.append(f"3x_snap_drift_{idx}")
        diffs.extend(diff_normalized_obs(normalize_obs(obs_w, "N3"), normalize_obs(curr.observe(), "N3")))
        return diffs
    finally:
        backend.close() if hasattr(backend, "close") else None


def _check_post_commit_surface_ui_loss(workflow_id: str, input_data: dict[str, Any], post_cut: int, clock_seed: int) -> bool:
    """Verify observe_surface_ui() detects RAM loss under -D at post-commit while observe() remains intact."""
    clock = FakeClock()
    clock.advance(clock_seed % 86400)
    backend = create_backend(workflow_id, input_data, clock)
    try:
        uid = input_data["user_id"]
        did = input_data["device_id"]
        pre = create_session(workflow_id, backend, clock, uid, did, 0)
        execute_prefix_steps(pre, input_data, post_cut)
        expected_ui = pre.observe_surface_ui()
        snap_no_d = pre.save(post_cut, CONFIG_TO_FLAGS["-D"])

        post = create_session(workflow_id, backend, clock, uid, did, 1)
        if not post.restore(snap_no_d, uid, did):
            return False
        actual_ui = post.observe_surface_ui()
        return expected_ui != actual_ui
    finally:
        backend.close() if hasattr(backend, "close") else None


def _adversarial_input_a(variant_idx: int, seed: int) -> dict[str, Any]:
    variant = variant_idx % 4
    base = generate_inputs("A", 1, seed=seed)[0]
    if variant == 0:
        # Unicode + quotes/backslashes/semicolons + has_dependents=True with empty dependents
        base["has_dependents"] = True
        base["steps"][1] = {
            "full_name": 'Trần Minh "Anh"; \\n',
            "email": "test.user+unicode@example.edu",
            "national_id": "001206000123",
            "has_dependents": True,
        }
        base["steps"][2] = {"dependents": []}
    elif variant == 1:
        # 8 unsorted dependents
        base["has_dependents"] = True
        base["steps"][1]["has_dependents"] = True
        base["steps"][2] = {
            "dependents": [
                {"name": f"Dep_{i}", "relation": "child" if i % 2 else "parent", "age": 30 - i * 3}
                for i in (7, 2, 5, 0, 6, 1, 4, 3)
            ]
        }
    elif variant == 2:
        # Empty attachment and declared=False
        base["steps"][3] = {"attachment_name": "", "raw_content": ""}
        base["steps"][4] = {"declared": False}
    else:
        # Larger 4 KB attachment + non-ASCII user_id
        base["user_id"] = f"người_dùng_{variant_idx}"
        base["steps"][3] = {"attachment_name": "large_hồ_sơ.pdf", "raw_content": ("A1;B2\\C3\n" * 450)[:4096]}
    return base


def _adversarial_input_b(variant_idx: int, seed: int) -> dict[str, Any]:
    variant = variant_idx % 4
    if variant == 0:
        # IEEE-754 tricky floats: 0.1 + 0.2
        items = [
            {"item_id": "item_z", "qty": 1, "unit_price": 0.1},
            {"item_id": "item_a", "qty": 1, "unit_price": 0.2},
            {"item_id": "item_m", "qty": 3, "unit_price": 19.99},
        ]
        inv = [
            {"warehouse_id": "wh_adv", "item_id": it["item_id"], "stock": 50, "unit_price": it["unit_price"]}
            for it in items
        ]
        bal = 1000.0
    elif variant == 1:
        # Duplicate item_id lines in a single order
        items = [
            {"item_id": "dup_sku", "qty": 2, "unit_price": 12.5},
            {"item_id": "other_sku", "qty": 1, "unit_price": 45.0},
            {"item_id": "dup_sku", "qty": 3, "unit_price": 12.5},
        ]
        inv = [
            {"warehouse_id": "wh_adv", "item_id": "dup_sku", "stock": 40, "unit_price": 12.5},
            {"warehouse_id": "wh_adv", "item_id": "other_sku", "stock": 20, "unit_price": 45.0},
            {"warehouse_id": "wh_adv", "item_id": "untouched_sku", "stock": 99, "unit_price": 5.0},
        ]
        bal = 2000.0
    elif variant == 2:
        # Unsorted 5-item order
        items = [
            {"item_id": f"sku_{k}", "qty": k + 1, "unit_price": 10.25 + k}
            for k in (4, 1, 3, 0, 2)
        ]
        inv = [
            {"warehouse_id": "wh_adv", "item_id": f"sku_{k}", "stock": 100, "unit_price": 10.25 + k}
            for k in range(5)
        ]
        bal = 5000.0
    else:
        # High-quantity / high-amount order
        base = generate_inputs("B", 1, seed=seed)[0]
        for line in base["steps"][2]["items"]:
            line["qty"] = 10
        first_item = base["steps"][2]["items"][0]["item_id"]
        for inv_row in base["seed_state"]["inventory"]:
            inv_row["stock"] = max(inv_row["stock"], 100)
        order_tot = sum(it["qty"] * it["unit_price"] for it in base["steps"][2]["items"])
        base["seed_state"]["customers"][0]["balance"] = round(order_tot * 5 + 500.0, 2)
        return base

    return {
        "user_id": f"adv_u_{variant_idx}",
        "device_id": "adv_dev_1",
        "alt_device_id": "adv_dev_2",
        "other_user_id": "adv_other_u",
        "other_device_id": "adv_other_dev",
        "seed_state": {
            "customers": [{"customer_id": f"adv_cust_{variant_idx}", "balance": bal}],
            "inventory": inv,
        },
        "steps": {
            1: {"customer_id": f"adv_cust_{variant_idx}", "warehouse_id": "wh_adv"},
            2: {"items": items},
            3: {"confirm_payment": True},
            4: {"confirmed": True},
        },
    }


def _verify_b_conservation(inp: dict[str, Any], clock_seed: int) -> list[str]:
    """Verify exact financial & inventory conservation on B_full and 2x debit on -R MR4."""
    errs: list[str] = []
    init_bal = float(inp["seed_state"]["customers"][0]["balance"])
    init_stock = {row["item_id"]: int(row["stock"]) for row in inp["seed_state"]["inventory"]}
    ordered_qty: dict[str, int] = {}
    for line in inp["steps"][2]["items"]:
        ordered_qty[line["item_id"]] = ordered_qty.get(line["item_id"], 0) + int(line["qty"])
    total_amt = round(sum(it["qty"] * it["unit_price"] for it in inp["steps"][2]["items"]), 2)

    obs_w, _ = run_continuous("B", inp, clock_seed=clock_seed)
    if round(init_bal - obs_w["customer_balance"], 2) != total_amt:
        errs.append(f"B_balance_mismatch: init={init_bal} final={obs_w['customer_balance']} total={total_amt}")
    for item_id, qty0 in init_stock.items():
        expected_stock = qty0 - ordered_qty.get(item_id, 0)
        if obs_w["inventory_stock"].get(item_id) != expected_stock:
            errs.append(f"B_stock_mismatch:{item_id}")

    # Verify -R at cut 3 under MR4 creates exactly 2x debit & stock deduction
    clock = FakeClock()
    clock.advance(clock_seed % 86400)
    backend = create_backend("B", inp, clock)
    try:
        uid = inp["user_id"]
        did = inp["device_id"]
        pre = create_session("B", backend, clock, uid, did, 0)
        execute_prefix_steps(pre, inp, 3)
        snap_no_r = pre.save(3, CONFIG_TO_FLAGS["-R"])
        post = create_session("B", backend, clock, uid, did, 1)
        post.restore(snap_no_r, uid, did)
        post.run_step(4, inp["steps"][4])
        post.replay_effect()
        obs_r = post.observe()
        if obs_r["ledger_count"] != 2:
            errs.append(f"B_no_R_ledger_count={obs_r['ledger_count']}")
        if round(init_bal - obs_r["customer_balance"], 2) != round(2 * total_amt, 2):
            errs.append("B_no_R_double_debit_mismatch")
    finally:
        backend.close()
    return errs


def run_stress_loop(
    rounds: int,
    base_seed: int,
    config_path: Path,
    out_csv: Path,
    verbose: bool = True,
) -> tuple[list[dict[str, Any]], int, int]:
    """Run ``rounds`` rotating E1 stress-and-audit iterations. Return (rows, total_checks, total_bugs)."""
    with config_path.open("r", encoding="utf-8") as handle:
        cfg = yaml.safe_load(handle)
    validate_cuts_against_config(cfg)

    rows: list[dict[str, Any]] = []
    total_checks = 0
    total_bugs = 0
    subsets = _all_boundary_subsets()

    for r in range(1, rounds + 1):
        t0 = time.perf_counter()
        round_seed = base_seed + r * 997
        round_checks = 0
        round_bugs: list[str] = []

        a_struct_ratios: list[float] = []
        a_buf_ratios: list[float] = []
        b_struct_ratios: list[float] = []
        b_buf_ratios: list[float] = []

        for wf_idx, wf in enumerate(("A", "B")):
            wf_seed = round_seed + wf_idx * 100
            inputs = generate_inputs(wf, 5, seed=wf_seed)

            # Check A & B: Full suite + Idempotence + Orthogonal single ablations
            for idx, inp in enumerate(inputs):
                cuts = get_valid_cuts(wf, inp)
                for cp in cuts:
                    cseed = wf_seed + idx * 10 + cp.cut_k

                    # Full B_k under MR1, Idempotence, MR3, MR4, MR5
                    for mr_name, fn in (
                        ("MR1", check_mr1),
                        ("IDEM", check_idempotence),
                        ("MR3", check_mr3),
                        ("MR4", check_mr4),
                        ("MR5", check_mr5),
                    ):
                        round_checks += 1
                        res = fn(wf, inp, cp.cut_k, clock_seed=cseed)
                        if res.killed != 0:
                            round_bugs.append(f"r{r}:{wf}:in{idx}:k{cp.cut_k}:full_{mr_name}:{res.diff_fields}")
                        if mr_name == "MR1":
                            sr = res.bk_bytes / res.structural_bytes
                            br = res.bk_bytes / res.save_all_bytes
                            if not (0.0 < br <= sr < 1.0):
                                round_bugs.append(f"r{r}:{wf}:k{cp.cut_k}:ratio_bounds:{sr}:{br}")
                            if wf == "A":
                                a_struct_ratios.append(sr)
                                a_buf_ratios.append(br)
                            else:
                                b_struct_ratios.append(sr)
                                b_buf_ratios.append(br)

                    # Orthogonal -I
                    round_checks += 4
                    ri1 = check_mr1(wf, inp, cp.cut_k, flags=CONFIG_TO_FLAGS["-I"], clock_seed=cseed)
                    ri3 = check_mr3(wf, inp, cp.cut_k, flags=CONFIG_TO_FLAGS["-I"], clock_seed=cseed)
                    ri4 = check_mr4(wf, inp, cp.cut_k, flags=CONFIG_TO_FLAGS["-I"], clock_seed=cseed)
                    ri5 = check_mr5(wf, inp, cp.cut_k, flags=CONFIG_TO_FLAGS["-I"], clock_seed=cseed)
                    if (
                        ri1.killed != 0
                        or ri4.killed != 0
                        or ri5.killed != 0
                        or ri3.killed != 1
                        or ri3.diff_fields != ["cross_user_restore_allowed"]
                    ):
                        round_bugs.append(
                            f"r{r}:{wf}:k{cp.cut_k}:-I_ortho:{ri1.killed}/{ri3.diff_fields}/{ri4.killed}/{ri5.killed}"
                        )

                    # Orthogonal -D
                    round_checks += 1
                    rd1 = check_mr1(wf, inp, cp.cut_k, flags=CONFIG_TO_FLAGS["-D"], clock_seed=cseed)
                    exp_d = 0 if cp.cut_class == "post-commit" else 1
                    if rd1.killed != exp_d:
                        round_bugs.append(f"r{r}:{wf}:k{cp.cut_k}:-D_ortho:{rd1.killed}!=exp{exp_d}")

                    # Orthogonal -P
                    round_checks += 1
                    rp1 = check_mr1(wf, inp, cp.cut_k, flags=CONFIG_TO_FLAGS["-P"], clock_seed=cseed)
                    if rp1.killed != 1:
                        round_bugs.append(f"r{r}:{wf}:k{cp.cut_k}:-P_ortho:0")

                    # Orthogonal -R
                    round_checks += 4
                    rr1 = check_mr1(wf, inp, cp.cut_k, flags=CONFIG_TO_FLAGS["-R"], clock_seed=cseed)
                    rr3 = check_mr3(wf, inp, cp.cut_k, flags=CONFIG_TO_FLAGS["-R"], clock_seed=cseed)
                    rr4 = check_mr4(wf, inp, cp.cut_k, flags=CONFIG_TO_FLAGS["-R"], clock_seed=cseed)
                    rr5 = check_mr5(wf, inp, cp.cut_k, flags=CONFIG_TO_FLAGS["-R"], clock_seed=cseed)
                    exp_r4 = 1 if cp.cut_class == "post-commit" else 0
                    if rr1.killed != 0 or rr3.killed != 0 or rr5.killed != 0 or rr4.killed != exp_r4:
                        round_bugs.append(
                            f"r{r}:{wf}:k{cp.cut_k}:-R_ortho:{rr1.killed}/{rr3.killed}/{rr4.killed}/{rr5.killed}!=exp{exp_r4}"
                        )

                # Check A extra: 3x Idempotence + MR2 (2-cut, 3-cut, and repeated same-cut [k, k])
                rot_cp = cuts[(r + idx) % len(cuts)]
                round_checks += 1
                diffs_3x = _check_idempotence_3x(wf, inp, rot_cp.cut_k, clock_seed=wf_seed + idx)
                if diffs_3x:
                    round_bugs.append(f"r{r}:{wf}:in{idx}:3x_idem:{diffs_3x}")

                cut_ids = [c.cut_k for c in cuts]
                for chain in (
                    [rot_cp.cut_k, rot_cp.cut_k],
                    cut_ids[:2],
                    cut_ids[:3] if len(cut_ids) >= 3 else cut_ids,
                ):
                    round_checks += 1
                    rmr2 = check_mr2(wf, inp, chain, clock_seed=wf_seed + idx)
                    if rmr2.killed != 0 or rmr2.structural_bytes <= 0:
                        round_bugs.append(f"r{r}:{wf}:in{idx}:MR2_{chain}:{rmr2.diff_fields}")

            # Check B extra: surface UI loss at post-commit -D
            rot_inp = inputs[r % len(inputs)]
            rot_cuts = get_valid_cuts(wf, rot_inp)
            post_cut = rot_cuts[-1].cut_k
            round_checks += 1
            if not _check_post_commit_surface_ui_loss(wf, rot_inp, post_cut, clock_seed=wf_seed):
                round_bugs.append(f"r{r}:{wf}:surface_ui_loss_not_detected")

            # Check C: Power-set 15 proper subsets across (pre_cut, post_cut)
            pre_cut = rot_cuts[r % (len(rot_cuts) - 1)].cut_k
            for flags in subsets:
                any_killed = 0
                check_fns = (
                    (check_mr1, check_mr3, check_mr4, check_mr5)
                    if is_mr5_applicable(flags)
                    else (check_mr1, check_mr3, check_mr4)
                )
                for test_k in (pre_cut, post_cut):
                    for fn in check_fns:
                        round_checks += 1
                        res = fn(wf, rot_inp, test_k, flags=flags, clock_seed=wf_seed + 77)
                        any_killed = max(any_killed, res.killed)
                if any_killed != 1:
                    round_bugs.append(f"r{r}:{wf}:powerset_escaped:{flags}")

            # Check D: Rotating adversarial case
            adv_inp = _adversarial_input_a(r, wf_seed) if wf == "A" else _adversarial_input_b(r, wf_seed)
            for cp in get_valid_cuts(wf, adv_inp):
                for mr_name, fn in (
                    ("MR1", check_mr1),
                    ("IDEM", check_idempotence),
                    ("MR3", check_mr3),
                    ("MR4", check_mr4),
                    ("MR5", check_mr5),
                ):
                    round_checks += 1
                    res = fn(wf, adv_inp, cp.cut_k, clock_seed=wf_seed + 55)
                    if res.killed != 0:
                        round_bugs.append(f"r{r}:{wf}:adv_{mr_name}:k{cp.cut_k}:{res.diff_fields}")

            # Check E: Normalization monotonicity + Repeatability (0 flakiness)
            norm_k = rot_cuts[0].cut_k
            round_checks += 4
            lens = [
                len(check_mr1(wf, rot_inp, norm_k, norm_level=lvl, clock_seed=wf_seed + 33).diff_fields)
                for lvl in ("N0", "N1", "N2", "N3")
            ]
            if not (lens[0] > 0 and lens[3] == 0 and lens[3] <= lens[2] <= lens[1] <= lens[0]):
                round_bugs.append(f"r{r}:{wf}:norm_monotonicity:{lens}")

            round_checks += 2
            rep1 = check_mr1(wf, rot_inp, norm_k, clock_seed=wf_seed + 44)
            rep2 = check_mr1(wf, rot_inp, norm_k, clock_seed=wf_seed + 44)
            if (rep1.killed, rep1.diff_fields, rep1.bk_bytes, rep1.structural_bytes, rep1.save_all_bytes) != (
                rep2.killed,
                rep2.diff_fields,
                rep2.bk_bytes,
                rep2.structural_bytes,
                rep2.save_all_bytes,
            ):
                round_bugs.append(f"r{r}:{wf}:flaky_repeat")

        # Check E (Workflow B conservation on both regular and adversarial input)
        round_checks += 2
        round_bugs.extend(_verify_b_conservation(generate_inputs("B", 1, seed=round_seed + 500)[0], round_seed + 500))
        round_bugs.extend(_verify_b_conservation(_adversarial_input_b(r, round_seed + 600), round_seed + 600))

        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        total_checks += round_checks
        total_bugs += len(round_bugs)

        row = {
            "round_idx": r,
            "seed": round_seed,
            "checks_run": round_checks,
            "bugs_found": len(round_bugs),
            "a_struct_ratio": round(sum(a_struct_ratios) / len(a_struct_ratios), 4),
            "a_buf_ratio": round(sum(a_buf_ratios) / len(a_buf_ratios), 4),
            "b_struct_ratio": round(sum(b_struct_ratios) / len(b_struct_ratios), 4),
            "b_buf_ratio": round(sum(b_buf_ratios) / len(b_buf_ratios), 4),
            "duration_ms": round(elapsed_ms, 2),
        }
        rows.append(row)

        if round_bugs and verbose:
            print(f"[FAIL] Round {r} (seed={round_seed}): {len(round_bugs)} bugs -> {round_bugs[:3]}")
        elif verbose and (r == 1 or r % 20 == 0 or r == rounds):
            print(
                f"[STRESS] Round {r:>3}/{rounds} (seed={round_seed}) | checks={round_checks} bugs={len(round_bugs)} | "
                f"A(S={row['a_struct_ratio']:.4f}, B={row['a_buf_ratio']:.4f}) | "
                f"B(S={row['b_struct_ratio']:.4f}, B={row['b_buf_ratio']:.4f}) | {elapsed_ms:.1f}ms"
            )

    out_csv.parent.mkdir(parents=True, exist_ok=True)
    with out_csv.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(STRESS_CSV_COLUMNS)
        for row in rows:
            writer.writerow([row[col] for col in STRESS_CSV_COLUMNS])

    if verbose:
        a_s = [r["a_struct_ratio"] for r in rows]
        a_b = [r["a_buf_ratio"] for r in rows]
        b_s = [r["b_struct_ratio"] for r in rows]
        b_b = [r["b_buf_ratio"] for r in rows]
        print("-" * 100)
        print(f"[STRESS-E1 SUMMARY] Rounds={rounds} | Total Checks={total_checks} | Total Bugs={total_bugs} | CSV={out_csv}")
        for label, vals in (
            ("A Structural", a_s),
            ("A Buffered  ", a_b),
            ("B Structural", b_s),
            ("B Buffered  ", b_b),
        ):
            print(
                f"  {label}: min={min(vals):.4f} mean={statistics.mean(vals):.4f} "
                f"max={max(vals):.4f} std={statistics.stdev(vals) if len(vals) > 1 else 0.0:.4f}"
            )

    return rows, total_checks, total_bugs


def main() -> None:
    parser = argparse.ArgumentParser(description="Run N-round rotating stress-and-audit loop for Experiment E1.")
    parser.add_argument("--rounds", type=int, default=120, help="Number of rotating rounds to run.")
    parser.add_argument("--base-seed", type=int, default=20261207, help="Base deterministic seed.")
    parser.add_argument("--config", type=Path, default=Path("configs/default.yaml"), help="YAML config path.")
    parser.add_argument("--out", type=Path, default=Path("tables/e1_stress_120.csv"), help="Output CSV path.")
    args = parser.parse_args()

    _, _, total_bugs = run_stress_loop(
        rounds=args.rounds,
        base_seed=args.base_seed,
        config_path=args.config,
        out_csv=args.out,
        verbose=True,
    )
    if total_bugs > 0:
        raise SystemExit(f"Stress loop detected {total_bugs} bug(s) across {args.rounds} rounds.")


if __name__ == "__main__":
    main()
