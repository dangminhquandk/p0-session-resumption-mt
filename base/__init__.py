"""Baseline comparators (B1 end-to-end, B2 DLD-style, B4 single-MR)."""

from base.baselines import (
    CONFIG_ACTIVE_MRS,
    EvalOutcome,
    check_b1_end_to_end,
    check_b2_dld_style,
    evaluate_config_on_target,
    execute_mr_schedule,
)

__all__ = [
    "CONFIG_ACTIVE_MRS",
    "EvalOutcome",
    "check_b1_end_to_end",
    "check_b2_dld_style",
    "evaluate_config_on_target",
    "execute_mr_schedule",
]
