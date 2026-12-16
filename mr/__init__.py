"""Metamorphic relations (MR1-MR5), idempotence checker, normalization, and noise injection."""

from mr.noise import VALID_NOISE_LEVELS, make_noisy_factories
from mr.normalize import (
    VALID_NORM_LEVELS,
    VALID_NORM_PROFILES,
    diff_normalized_obs,
    normalize_obs,
)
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
    "VALID_NOISE_LEVELS",
    "VALID_NORM_LEVELS",
    "VALID_NORM_PROFILES",
    "check_idempotence",
    "check_mr1",
    "check_mr2",
    "check_mr3",
    "check_mr4",
    "check_mr5",
    "diff_normalized_obs",
    "make_noisy_factories",
    "normalize_obs",
    "run_continuous",
]
