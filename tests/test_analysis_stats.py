import math
import sys

import pytest

from analysis import stats


def test_stats_module_does_not_import_matplotlib() -> None:
    assert "matplotlib" not in sys.modules
    assert "matplotlib.pyplot" not in sys.modules


def test_wilson_interval_known_values() -> None:
    # 50% on n=100, z=1.96 -> exact closed form check
    z = 1.96
    rate, low, high = stats.wilson_interval(50, 100, z=z)
    assert rate == pytest.approx(0.5)
    expected_center = (0.5 + (z ** 2) / 200) / (1 + (z ** 2) / 100)
    expected_half = (z * math.sqrt((0.25 + (z ** 2) / 400) / 100)) / (1 + (z ** 2) / 100)
    assert low == pytest.approx(expected_center - expected_half, abs=1e-12)
    assert high == pytest.approx(expected_center + expected_half, abs=1e-12)

    # Edge cases: 0/20 and 20/20
    r0, l0, h0 = stats.wilson_interval(0, 20)
    assert r0 == 0.0
    assert l0 == 0.0
    assert 0.15 < h0 < 0.18  # ~0.1611

    r20, l20, h20 = stats.wilson_interval(20, 20)
    assert r20 == 1.0
    assert h20 == 1.0
    assert 0.82 < l20 < 0.85  # ~0.8389

    with pytest.raises(ValueError):
        stats.wilson_interval(0, 0)
    with pytest.raises(ValueError):
        stats.wilson_interval(21, 20)


def test_exact_mcnemar_hand_checked_tables() -> None:
    # No discordant pairs -> p = 1.0
    res_zero = stats.exact_mcnemar(0, 0)
    assert res_zero["n_discordant"] == 0
    assert res_zero["p_value"] == pytest.approx(1.0)

    # b=0, c=1 -> 2 * 0.5 = 1.0
    assert stats.exact_mcnemar(0, 1)["p_value"] == pytest.approx(1.0)

    # b=0, c=2 -> 2 * (0.5^2) = 0.5
    assert stats.exact_mcnemar(0, 2)["p_value"] == pytest.approx(0.5)

    # b=0, c=5 -> 2 * (0.5^5) = 0.0625
    assert stats.exact_mcnemar(0, 5)["p_value"] == pytest.approx(0.0625)

    # b=0, c=6 -> 2 * (0.5^6) = 0.03125
    assert stats.exact_mcnemar(0, 6)["p_value"] == pytest.approx(0.03125)

    # b=1, c=7 -> n=8 discordant; tail = (C(8,0)+C(8,1))/256 = 9/256; two-sided = 9/128
    assert stats.exact_mcnemar(1, 7)["p_value"] == pytest.approx(9.0 / 128.0)

    # Symmetry
    assert stats.exact_mcnemar(7, 1)["p_value"] == pytest.approx(9.0 / 128.0)


def test_paired_binary_comparison_counts() -> None:
    before = [True, False, False, True, False]
    after = [True, True, True, False, False]
    out = stats.paired_binary_comparison(before, after)

    assert out["n"] == 5
    assert out["both_pass"] == 1
    assert out["both_fail"] == 1
    assert out["unchanged"] == 2
    assert out["improved"] == 2
    assert out["regressed"] == 1
    assert out["n_discordant"] == 3
    assert out["rate_before"] == pytest.approx(2 / 5)
    assert out["rate_after"] == pytest.approx(3 / 5)
    # b=1, c=2 -> n=3; 2 * (C(3,0)+C(3,1))/8 = 2 * 4 / 8 = 1.0
    assert out["p_value"] == pytest.approx(1.0)


def test_bootstrap_median_diff_ci_is_deterministic_with_seed() -> None:
    before = [20.0, 22.0, 25.0, 24.0, 26.0, 28.0]
    after = [12.0, 14.0, 15.0, 16.0, 18.0, 20.0]

    res1 = stats.bootstrap_median_diff_ci(before, after, n_boot=2000, seed=42, paired=True)
    res2 = stats.bootstrap_median_diff_ci(before, after, n_boot=2000, seed=42, paired=True)
    assert res1 == res2

    assert res1["median_before"] == pytest.approx(24.5)
    assert res1["median_after"] == pytest.approx(15.5)
    assert res1["diff_median"] == pytest.approx(-9.0)
    assert res1["ci_low"] <= res1["diff_median"] <= res1["ci_high"]
    assert res1["ci_high"] < 0.0

    # Unpaired unequal lengths also supported deterministically
    res_unpaired_a = stats.bootstrap_median_diff_ci(
        before, after[:-1], n_boot=1000, seed=99, paired=False
    )
    res_unpaired_b = stats.bootstrap_median_diff_ci(
        before, after[:-1], n_boot=1000, seed=99, paired=False
    )
    assert res_unpaired_a == res_unpaired_b
    assert res_unpaired_a["n_before"] == 6
    assert res_unpaired_a["n_after"] == 5


def test_analyze_runs_loads_all_10_runs_and_compares_run6_without_matplotlib() -> None:
    from analysis import analyze_runs

    raw_runs, pq_df = analyze_runs.load_all_runs()
    assert "run6" in raw_runs
    assert "heldout_run6" in raw_runs
    assert len(pq_df) == (7 * 25) + (3 * 12)
    assert "pre_grounding_answer" in pq_df.columns

    summary_df = analyze_runs.build_run_summary(raw_runs)
    assert len(summary_df) == 10 * len(analyze_runs.RATE_METRICS)

    comps = analyze_runs.compute_paired_comparisons(raw_runs, seed=42, n_boot=500)
    pairs = {(c["before"], c["after"]) for c in comps}
    assert ("run5", "run6") in pairs
    assert ("baseline_current_scoring", "run6") in pairs
    assert ("heldout_after", "heldout_run6") in pairs
    assert "matplotlib" not in sys.modules


def test_summarize_repeats_and_count_question_flips() -> None:
    rep = stats.summarize_repeats([95.0, 90.0, 100.0])
    assert rep["n"] == 3
    assert rep["mean"] == pytest.approx(95.0)
    assert rep["std"] == pytest.approx(5.0)
    assert rep["min"] == pytest.approx(90.0)
    assert rep["max"] == pytest.approx(100.0)
    assert rep["range"] == pytest.approx(10.0)

    f1 = stats.count_question_flips([True, False, True])
    assert f1["adjacent_flips"] == 2
    assert f1["passes"] == 2
    assert f1["unstable"] is True

    f2 = stats.count_question_flips([False, False, True])
    assert f2["adjacent_flips"] == 1
    assert f2["passes"] == 1
    assert f2["unstable"] is True

    f3 = stats.count_question_flips([True, True, True])
    assert f3["adjacent_flips"] == 0
    assert f3["unstable"] is False
    assert "matplotlib" not in sys.modules
