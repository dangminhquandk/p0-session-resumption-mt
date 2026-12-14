"""Metamorphic relations (MR1-MR5), idempotence checker, and observation normalization."""

from mr.normalize import VALID_NORM_LEVELS, diff_normalized_obs, normalize_obs
from mr.relations import (
    CheckResult,
    check_idempotence,
    check_mr1,
    check_mr2,
    check_mr3,
    check_mr4,
    check_mr5,
    run_continuous,
)

__all__ = [
    "CheckResult",
    "VALID_NORM_LEVELS",
    "check_idempotence",
    "check_mr1",
    "check_mr2",
    "check_mr3",
    "check_mr4",
    "check_mr5",
    "diff_normalized_obs",
    "normalize_obs",
    "run_continuous",
]
