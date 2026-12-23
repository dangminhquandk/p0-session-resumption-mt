"""Deterministic statistical tests and effect-size helpers for P0 experiments (E2-E4)."""

from __future__ import annotations

import math
import random
import statistics
from typing import Sequence

from scipy import stats


def vargha_delaney_a12(x: Sequence[float], y: Sequence[float]) -> float:
    """Compute exact Vargha-Delaney A12 effect size: P(X > Y) + 0.5 * P(X == Y)."""
    n_x = len(x)
    n_y = len(y)
    if n_x == 0 or n_y == 0:
        raise ValueError("vargha_delaney_a12 requires non-empty sequences x and y")

    wins = 0.0
    for xi in x:
        xf = float(xi)
        for yj in y:
            yf = float(yj)
            if xf > yf:
                wins += 1.0
            elif xf == yf:
                wins += 0.5
    return wins / (n_x * n_y)


def wilcoxon_paired(
    x: Sequence[float],
    y: Sequence[float],
    alternative: str = "two-sided",
) -> tuple[float, float]:
    """Run paired Wilcoxon signed-rank test on (x, y), handling all-zero differences safely."""
    if len(x) != len(y):
        raise ValueError(f"wilcoxon_paired requires equal lengths, got {len(x)} vs {len(y)}")
    if len(x) == 0:
        raise ValueError("wilcoxon_paired requires at least one pair")
    if alternative not in ("two-sided", "greater", "less"):
        raise ValueError(f"Unsupported alternative: {alternative!r}")

    # Suppress floating-point noise before ranking mathematically tied differences.
    diffs = [round(float(xi) - float(yi), 12) for xi, yi in zip(x, y)]
    if all(d == 0.0 for d in diffs):
        return (0.0, 1.0)

    res = stats.wilcoxon(diffs, zero_method="wilcox", alternative=alternative, method="auto")
    return (float(res.statistic), float(res.pvalue))


def holm_step_down(p_values: Sequence[float]) -> list[float]:
    """Apply Holm-Bonferroni step-down multiplicity correction, preserving original order."""
    m = len(p_values)
    if m == 0:
        return []
    for p in p_values:
        if not (0.0 <= float(p) <= 1.0) or math.isnan(float(p)):
            raise ValueError(f"Invalid p-value for Holm correction: {p!r}")

    indexed = sorted(enumerate(float(p) for p in p_values), key=lambda item: item[1])
    adjusted = [0.0] * m
    running_max = 0.0
    for rank, (orig_idx, p_val) in enumerate(indexed):
        scaled = (m - rank) * p_val
        running_max = min(1.0, max(running_max, scaled))
        adjusted[orig_idx] = running_max
    return adjusted


def wilson_ci(successes: int, total: int, confidence: float = 0.95) -> tuple[float, float]:
    """Compute exact Wilson score confidence interval clamped to [0.0, 1.0]."""
    if total <= 0:
        raise ValueError(f"total must be > 0, got {total!r}")
    if successes < 0 or successes > total:
        raise ValueError(f"successes must be in [0, {total}], got {successes!r}")
    if not (0.0 < confidence < 1.0):
        raise ValueError(f"confidence must be in (0, 1), got {confidence!r}")

    p_hat = successes / total
    z = float(stats.norm.ppf(1.0 - (1.0 - confidence) / 2.0))
    z2 = z * z
    denom = 1.0 + z2 / total
    center = (p_hat + z2 / (2.0 * total)) / denom
    margin = (z / denom) * math.sqrt((p_hat * (1.0 - p_hat) + z2 / (4.0 * total)) / total)
    low = max(0.0, center - margin)
    high = min(1.0, center + margin)
    return (low, high)


def two_proportion_z_test(
    k1: int,
    n1: int,
    k2: int,
    n2: int,
    alternative: str = "two-sided",
) -> tuple[float, float]:
    """Compute pooled two-proportion z-test returning (z_stat, p_value)."""
    if n1 <= 0 or n2 <= 0:
        raise ValueError(f"Sample sizes must be > 0, got n1={n1}, n2={n2}")
    if k1 < 0 or k1 > n1 or k2 < 0 or k2 > n2:
        raise ValueError(f"Invalid counts k1={k1}/{n1}, k2={k2}/{n2}")
    if alternative not in ("two-sided", "greater", "less"):
        raise ValueError(f"Unsupported alternative: {alternative!r}")

    p1 = k1 / n1
    p2 = k2 / n2
    p_pool = (k1 + k2) / (n1 + n2)
    if p_pool <= 0.0 or p_pool >= 1.0:
        return (0.0, 1.0)

    se = math.sqrt(p_pool * (1.0 - p_pool) * (1.0 / n1 + 1.0 / n2))
    if se == 0.0:
        return (0.0, 1.0)
    z = (p1 - p2) / se

    if alternative == "two-sided":
        p_val = float(2.0 * stats.norm.sf(abs(z)))
    elif alternative == "greater":
        p_val = float(stats.norm.sf(z))
    else:
        p_val = float(stats.norm.cdf(z))
    return (float(z), min(1.0, max(0.0, p_val)))


def _validate_binary_pair(
    x_bin: Sequence[int | float],
    y_bin: Sequence[int | float],
) -> tuple[list[int], list[int]]:
    if len(x_bin) != len(y_bin):
        raise ValueError(f"Paired binary inputs must have equal length, got {len(x_bin)} vs {len(y_bin)}")
    if len(x_bin) == 0:
        raise ValueError("Paired binary inputs must be non-empty")
    xs: list[int] = []
    ys: list[int] = []
    for xi, yi in zip(x_bin, y_bin):
        if xi not in (0, 1) or yi not in (0, 1):
            raise ValueError(f"Paired binary inputs must contain only 0/1 values, got ({xi!r}, {yi!r})")
        xs.append(int(xi))
        ys.append(int(yi))
    return xs, ys


def exact_mcnemar_test(
    x_bin: Sequence[int | float],
    y_bin: Sequence[int | float],
    alternative: str = "two-sided",
) -> tuple[int, int, float]:
    """Compute exact McNemar test on paired binary outcomes; returns (b, c, p_value)."""
    if alternative not in ("two-sided", "greater", "less"):
        raise ValueError(f"Unsupported alternative: {alternative!r}")
    xs, ys = _validate_binary_pair(x_bin, y_bin)
    b = sum(1 for xi, yi in zip(xs, ys) if xi == 1 and yi == 0)
    c = sum(1 for xi, yi in zip(xs, ys) if xi == 0 and yi == 1)
    if b + c == 0:
        return (0, 0, 1.0)
    res = stats.binomtest(b, n=b + c, p=0.5, alternative=alternative)
    return (b, c, min(1.0, max(0.0, float(res.pvalue))))


def paired_proportion_diff_ci(
    x_bin: Sequence[int | float],
    y_bin: Sequence[int | float],
    confidence: float = 0.95,
) -> tuple[float, float, float]:
    """Compute paired risk difference (p_x - p_y) and Newcombe score CI clamped to [-1, 1]."""
    if not (0.0 < confidence < 1.0):
        raise ValueError(f"confidence must be in (0, 1), got {confidence!r}")
    xs, ys = _validate_binary_pair(x_bin, y_bin)
    n = len(xs)
    a = sum(1 for xi, yi in zip(xs, ys) if xi == 1 and yi == 1)
    b = sum(1 for xi, yi in zip(xs, ys) if xi == 1 and yi == 0)
    c = sum(1 for xi, yi in zip(xs, ys) if xi == 0 and yi == 1)
    d = sum(1 for xi, yi in zip(xs, ys) if xi == 0 and yi == 0)

    r1 = a + b
    r2 = c + d
    c1 = a + c
    c2 = b + d

    p1 = r1 / n
    p2 = c1 / n
    diff = p1 - p2

    l1, u1 = wilson_ci(r1, n, confidence=confidence)
    l2, u2 = wilson_ci(c1, n, confidence=confidence)

    denom_sq = float(r1 * r2 * c1 * c2)
    if denom_sq <= 0.0:
        phi = 0.0
    else:
        num = float(a * d - b * c)
        if num > 0.0:
            num = max(0.0, num - n / 2.0)
        phi = num / math.sqrt(denom_sq)

    dl = p1 - l1
    du = u1 - p1
    el = p2 - l2
    eu = u2 - p2

    delta = math.sqrt(max(0.0, dl * dl - 2.0 * phi * dl * eu + eu * eu))
    epsilon = math.sqrt(max(0.0, du * du - 2.0 * phi * du * el + el * el))

    ci_low = max(-1.0, diff - delta)
    ci_high = min(1.0, diff + epsilon)
    return (float(diff), float(ci_low), float(ci_high))


def paired_diff_bootstrap_ci(
    x: Sequence[float],
    y: Sequence[float],
    confidence: float = 0.95,
    n_boot: int = 5000,
    seed: int = 20261207,
) -> tuple[float, float, float]:
    """Compute paired mean difference (x - y) and deterministic percentile bootstrap CI."""
    if len(x) != len(y):
        raise ValueError(f"paired_diff_bootstrap_ci requires equal lengths, got {len(x)} vs {len(y)}")
    if len(x) == 0:
        raise ValueError("paired_diff_bootstrap_ci requires at least one pair")
    if not (0.0 < confidence < 1.0):
        raise ValueError(f"confidence must be in (0, 1), got {confidence!r}")
    if n_boot <= 0:
        raise ValueError(f"n_boot must be > 0, got {n_boot!r}")

    diffs = [float(xi) - float(yi) for xi, yi in zip(x, y)]
    mean_diff = float(statistics.mean(diffs))
    if all(d == diffs[0] for d in diffs):
        return (mean_diff, mean_diff, mean_diff)

    n = len(diffs)
    rng = random.Random(seed)
    boot_means = [
        statistics.fmean(diffs[rng.randrange(n)] for _ in range(n))
        for _ in range(n_boot)
    ]
    boot_means.sort()
    alpha = (1.0 - confidence) / 2.0
    lo_idx = max(0, min(n_boot - 1, int(math.floor(alpha * (n_boot - 1)))))
    hi_idx = max(0, min(n_boot - 1, int(math.ceil((1.0 - alpha) * (n_boot - 1)))))
    return (mean_diff, float(boot_means[lo_idx]), float(boot_means[hi_idx]))
