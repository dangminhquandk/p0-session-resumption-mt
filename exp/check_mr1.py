"""Milestone 11/12/2026 verification runner: clean SUT passes MR1 on Workflows A and B."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

from exp.schema import validate_config
from gen.cuts import get_valid_cuts
from gen.inputs import generate_inputs
from mr.normalize import diff_normalized_obs, normalize_obs
from mr.relations import check_mr1, run_continuous
from sut.reference import reference_observe


def verify_mr1_milestone(config_path: Path) -> int:
    """Verify clean SUT matches reference model and passes MR1 on all valid cuts for A and B."""
    cfg = validate_config(config_path)
    base_seed = int(cfg["base_seed"])
    n_inputs = int(cfg.get("e1_random_inputs_per_workflow", 5))
    norm_level = str(cfg.get("default_norm_level", "N3"))

    total_violations = 0
    print(f"[MR1 Milestone 11/12] config={config_path} base_seed={base_seed} norm={norm_level}")
    print(f"{'Workflow':<10} {'Inputs':<8} {'Checks':<8} {'Passed':<8} {'Violations':<12} {'RefMatch'}")
    print("-" * 64)

    for wf_idx, wf in enumerate(("A", "B")):
        inputs = generate_inputs(wf, n_inputs, seed=base_seed + wf_idx * 100)
        ref_matches = 0
        checks = 0
        passed = 0
        wf_violations = 0

        for inp_idx, inp in enumerate(inputs):
            obs_w, _ = run_continuous(wf, inp, clock_seed=inp_idx)
            ref_obs = reference_observe(wf, inp)
            ref_diffs = diff_normalized_obs(
                normalize_obs(ref_obs, norm_level),
                normalize_obs(obs_w, norm_level),
            )
            if not ref_diffs:
                ref_matches += 1
            else:
                wf_violations += 1

            for cp in get_valid_cuts(wf, inp):
                checks += 1
                res = check_mr1(
                    wf,
                    inp,
                    cp.cut_k,
                    norm_level=norm_level,
                    clock_seed=100 + inp_idx * 10 + cp.cut_k,
                )
                if res.killed == 0:
                    passed += 1
                else:
                    wf_violations += 1
                    print(f"[FAIL] wf={wf} input={inp_idx} cut_k={cp.cut_k}: {res.details}")

        total_violations += wf_violations
        print(
            f"{wf:<10} {len(inputs):<8} {checks:<8} {passed:<8} "
            f"{wf_violations:<12} {ref_matches}/{len(inputs)}"
        )

    if total_violations > 0:
        print(f"[MR1 Milestone 11/12] FAIL ({total_violations} violation(s))")
        return 1
    print("[MR1 Milestone 11/12] PASS: Clean Workflow A and Workflow B satisfy MR1 on all valid cuts.")
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description="Verify 11/12 milestone: clean A & B pass MR1.")
    parser.add_argument(
        "--config",
        type=Path,
        default=Path("configs/default.yaml"),
        help="Path to draft YAML config.",
    )
    args = parser.parse_args()
    sys.exit(verify_mr1_milestone(args.config))


if __name__ == "__main__":
    main()
