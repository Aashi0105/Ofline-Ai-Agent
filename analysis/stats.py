"""Pure statistical helpers for Offline AI Agent evaluation analysis (no plotting imports)."""

from __future__ import annotations

import math
from typing import Any, Sequence

import numpy as np

DEFAULT_Z_95 = 1.959963984540054


def wilson_interval(
    successes: int,
    total: int,
    z: float = DEFAULT_Z_95,
) -> tuple[float, float, float]:
    """Compute (rate, lower, upper) using the Wilson score confidence interval on [0.0, 1.0]."""
    if total <= 0:
        raise ValueError("total must be a positive integer.")
    if successes < 0 or successes > total:
        raise ValueError("successes must satisfy 0 <= successes <= total.")
    if z <= 0:
        raise ValueError("z must be positive.")

    p_hat = successes / total
    z2 = z * z
    denom = 1.0 + z2 / total
    center = (p_hat + z2 / (2.0 * total)) / denom
    half_width = (z * math.sqrt((p_hat * (1.0 - p_hat) + z2 / (4.0 * total)) / total)) / denom

    lower = max(0.0, center - half_width)
    upper = min(1.0, center + half_width)
    return p_hat, lower, upper


def _exact_binomial_pmf(i: int, n: int, p: float = 0.5) -> float:
    if n <= 1000:
        return math.comb(n, i) * (p ** i) * ((1.0 - p) ** (n - i))
    log_comb = math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1)
    log_prob = log_comb + i * math.log(p) + (n - i) * math.log(1.0 - p)
    return math.exp(log_prob)


def exact_mcnemar(b: int, c: int) -> dict[str, Any]:
    """Run an exact two-sided McNemar test on discordant counts (b=before-only, c=after-only)."""
    if b < 0 or c < 0:
        raise ValueError("Discordant counts b and c must be non-negative.")

    n_discordant = b + c
    if n_discordant == 0:
        return {
            "b_regressed": b,
            "c_improved": c,
            "n_discordant": 0,
            "p_value": 1.0,
        }

    k = min(b, c)
    tail = sum(_exact_binomial_pmf(i, n_discordant, 0.5) for i in range(k + 1))
    p_value = min(1.0, 2.0 * tail)
    return {
        "b_regressed": b,
        "c_improved": c,
        "n_discordant": n_discordant,
        "p_value": p_value,
    }


def paired_binary_comparison(
    before: Sequence[bool],
    after: Sequence[bool],
) -> dict[str, Any]:
    """Compare aligned boolean outcomes and run an exact two-sided McNemar test."""
    if len(before) != len(after):
        raise ValueError("before and after sequences must have equal length.")
    if len(before) == 0:
        raise ValueError("before and after sequences must not be empty.")

    both_pass = 0
    both_fail = 0
    regressed = 0  # b: True -> False
    improved = 0   # c: False -> True

    for prev_ok, next_ok in zip(before, after):
        p = bool(prev_ok)
        q = bool(next_ok)
        if p and q:
            both_pass += 1
        elif (not p) and (not q):
            both_fail += 1
        elif p and (not q):
            regressed += 1
        else:
            improved += 1

    mc = exact_mcnemar(regressed, improved)
    return {
        "n": len(before),
        "both_pass": both_pass,
        "both_fail": both_fail,
        "unchanged": both_pass + both_fail,
        "regressed": regressed,
        "improved": improved,
        "rate_before": sum(bool(x) for x in before) / len(before),
        "rate_after": sum(bool(x) for x in after) / len(after),
        "n_discordant": mc["n_discordant"],
        "p_value": mc["p_value"],
    }


def bootstrap_median_diff_ci(
    values_before: Sequence[float],
    values_after: Sequence[float],
    n_boot: int = 10000,
    seed: int = 42,
    paired: bool = True,
    ci: float = 0.95,
) -> dict[str, Any]:
    """Seeded bootstrap confidence interval for median(values_after) - median(values_before)."""
    if len(values_before) == 0 or len(values_after) == 0:
        raise ValueError("Both value sequences must be non-empty.")
    if n_boot <= 0:
        raise ValueError("n_boot must be positive.")
    if not (0.0 < ci < 1.0):
        raise ValueError("ci must satisfy 0 < ci < 1.")

    arr_before = np.asarray(values_before, dtype=float)
    arr_after = np.asarray(values_after, dtype=float)

    if paired and len(arr_before) != len(arr_after):
        raise ValueError("Paired bootstrap requires equal-length arrays.")

    med_before = float(np.median(arr_before))
    med_after = float(np.median(arr_after))
    observed_diff = med_after - med_before

    rng = np.random.default_rng(seed)
    n_b = len(arr_before)
    n_a = len(arr_after)

    if paired:
        idx = rng.integers(0, n_b, size=(n_boot, n_b))
        diffs = np.median(arr_after[idx], axis=1) - np.median(arr_before[idx], axis=1)
    else:
        idx_b = rng.integers(0, n_b, size=(n_boot, n_b))
        idx_a = rng.integers(0, n_a, size=(n_boot, n_a))
        diffs = np.median(arr_after[idx_a], axis=1) - np.median(arr_before[idx_b], axis=1)

    alpha = 1.0 - ci
    ci_low = float(np.quantile(diffs, alpha / 2.0))
    ci_high = float(np.quantile(diffs, 1.0 - alpha / 2.0))

    return {
        "n_before": n_b,
        "n_after": n_a,
        "paired": paired,
        "n_boot": n_boot,
        "seed": seed,
        "ci_level": ci,
        "median_before": med_before,
        "median_after": med_after,
        "diff_median": observed_diff,
        "ci_low": ci_low,
        "ci_high": ci_high,
    }


def summarize_repeats(values: Sequence[float]) -> dict[str, Any]:
    """Compute n, mean, sample std (ddof=1), min, max, and range across repeat runs."""
    arr = np.asarray(values, dtype=float)
    n = int(arr.size)
    if n == 0:
        raise ValueError("values must not be empty.")
    mean = float(np.mean(arr))
    std_sample = float(np.std(arr, ddof=1)) if n > 1 else 0.0
    v_min = float(np.min(arr))
    v_max = float(np.max(arr))
    return {
        "n": n,
        "values": [float(x) for x in arr],
        "mean": mean,
        "std": std_sample,
        "min": v_min,
        "max": v_max,
        "range": v_max - v_min,
    }


def count_question_flips(outcomes: Sequence[bool]) -> dict[str, Any]:
    """Count adjacent pass/fail transitions and overall instability for a sequence of repeat bools."""
    seq = [bool(x) for x in outcomes]
    if not seq:
        raise ValueError("outcomes must not be empty.")
    adjacent_flips = sum(1 for a, b in zip(seq, seq[1:]) if a != b)
    passes = sum(1 for x in seq if x)
    return {
        "n": len(seq),
        "outcomes": seq,
        "passes": passes,
        "failures": len(seq) - passes,
        "adjacent_flips": adjacent_flips,
        "unstable": len(set(seq)) > 1,
    }
