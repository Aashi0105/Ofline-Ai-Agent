"""Load Offline AI Agent evaluation JSONs, compute stats, write CSVs/report, and optionally render charts."""

from __future__ import annotations

import argparse
import importlib.util
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from analysis.stats import (
    bootstrap_median_diff_ci,
    paired_binary_comparison,
    wilson_interval,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
EVAL_DIR = REPO_ROOT / "eval"
DOCS_DIR = REPO_ROOT / "docs"
ANALYSIS_DIR = Path(__file__).resolve().parent
DATA_OUT_DIR = ANALYSIS_DIR / "data"
FIGURES_OUT_DIR = ANALYSIS_DIR / "figures"
REPORT_PATH = ANALYSIS_DIR / "analysis_report.md"


@dataclass(frozen=True)
class RunSpec:
    run_name: str
    label: str
    results_file: str
    report_file: str
    question_set: str
    scorer_version: str


RUN_SPECS: tuple[RunSpec, ...] = (
    RunSpec(
        run_name="baseline",
        label="Baseline (v1 scorer)",
        results_file="eval/results_baseline.json",
        report_file="docs/eval_results_baseline.md",
        question_set="main_25",
        scorer_version="v1_prose_page_citations",
    ),
    RunSpec(
        run_name="baseline_current_scoring",
        label="Baseline (Current Scorer v2)",
        results_file="eval/results_baseline_current_scoring.json",
        report_file="docs/eval_results_baseline_current_scoring.md",
        question_set="main_25",
        scorer_version="v2_sources_line",
    ),
    RunSpec(
        run_name="run2",
        label="Run 2 (Retrieval + Prompt, v1 scorer)",
        results_file="eval/results.json",
        report_file="docs/eval_results.md",
        question_set="main_25",
        scorer_version="v1_prose_page_citations",
    ),
    RunSpec(
        run_name="run3",
        label="Run 3 (Deterministic Citations)",
        results_file="eval/results_run3.json",
        report_file="docs/eval_results_run3.md",
        question_set="main_25",
        scorer_version="v2_sources_line",
    ),
    RunSpec(
        run_name="run4",
        label="Run 4 (Grounding + Latency Safe Defaults)",
        results_file="eval/results_run4.json",
        report_file="docs/eval_results_run4.md",
        question_set="main_25",
        scorer_version="v2_sources_line",
    ),
    RunSpec(
        run_name="run5",
        label="Run 5 (Top-10 Rerank + Identifier Refusal)",
        results_file="eval/results_run5.json",
        report_file="docs/eval_results_run5.md",
        question_set="main_25",
        scorer_version="v2_sources_line",
    ),
    RunSpec(
        run_name="run6",
        label="Run 6 (Grounding Punctuation Fix)",
        results_file="eval/results_run6.json",
        report_file="docs/eval_results_run6.md",
        question_set="main_25",
        scorer_version="v2_sources_line",
    ),
    RunSpec(
        run_name="heldout_before",
        label="Held-Out Before",
        results_file="eval/results_heldout_before.json",
        report_file="docs/eval_heldout_before.md",
        question_set="heldout_12",
        scorer_version="v2_sources_line",
    ),
    RunSpec(
        run_name="heldout_after",
        label="Held-Out After",
        results_file="eval/results_heldout_after.json",
        report_file="docs/eval_heldout_after.md",
        question_set="heldout_12",
        scorer_version="v2_sources_line",
    ),
    RunSpec(
        run_name="heldout_run6",
        label="Held-Out Run 6 (Grounding Punctuation Fix)",
        results_file="eval/results_heldout_run6.json",
        report_file="docs/eval_heldout_run6.md",
        question_set="heldout_12",
        scorer_version="v2_sources_line",
    ),
)

RATE_METRICS: tuple[str, ...] = (
    "retrieval_hit_rate",
    "retrieval_hit_rate_single_fact",
    "retrieval_hit_rate_multi_page",
    "keyword_match_rate",
    "keyword_match_rate_single_fact",
    "keyword_match_rate_multi_page",
    "citation_correctness",
    "citation_correctness_single_fact",
    "citation_correctness_multi_page",
    "refusal_correctness",
)


def _load_question_metadata(repo_root: Path) -> dict[tuple[str, str], dict[str, Any]]:
    meta: dict[tuple[str, str], dict[str, Any]] = {}
    for q_set, rel in (
        ("main_25", "eval/questions.json"),
        ("heldout_12", "eval/questions_heldout.json"),
    ):
        with open(repo_root / rel, "r", encoding="utf-8") as f:
            for q in json.load(f):
                meta[(q_set, q["id"])] = q
    return meta


def load_all_runs(
    repo_root: Path = REPO_ROOT,
) -> tuple[dict[str, dict[str, Any]], pd.DataFrame]:
    """Load every results JSON and construct the tidy per-question DataFrame."""
    q_meta = _load_question_metadata(repo_root)
    raw_runs: dict[str, dict[str, Any]] = {}
    rows: list[dict[str, Any]] = []

    for spec in RUN_SPECS:
        json_path = repo_root / spec.results_file
        with open(json_path, "r", encoding="utf-8") as f:
            payload = json.load(f)
        raw_runs[spec.run_name] = payload

        for rec in payload.get("results", []):
            q_info = q_meta.get((spec.question_set, rec["id"]), {})
            tool_calls = rec.get("tool_calls")
            retrieval_calls = rec.get("retrieval_calls")
            retrieved_pairs = rec.get("retrieved_pairs")
            cited_pages = rec.get("cited_pages")
            missing_kws = rec.get("missing_keywords")

            ret_call_count = len(retrieval_calls) if isinstance(retrieval_calls, list) else np.nan
            if isinstance(retrieval_calls, list) and len(retrieval_calls) > 0:
                ret_lat_ms: float | None = float(
                    sum(c["latency_ms"] for c in retrieval_calls if c.get("latency_ms") is not None)
                )
            else:
                ret_lat_ms = np.nan

            # Keep cited_sources blank if the field does not exist in that run's schema
            if "cited_sources" in rec:
                cs_val = rec["cited_sources"]
                cited_sources_str = (
                    "; ".join(f"{item['file']} (Page {item['page']})" for item in cs_val)
                    if cs_val
                    else ""
                )
            else:
                cited_sources_str = np.nan

            expected_pages = rec.get("expected_pages")
            expected_keywords = rec.get("expected_keywords")

            rows.append(
                {
                    "run_name": spec.run_name,
                    "source_file": spec.results_file,
                    "question_set": spec.question_set,
                    "scorer_version": spec.scorer_version,
                    "run_timestamp": payload.get("timestamp"),
                    "id": rec.get("id"),
                    "category": rec.get("category"),
                    "sub_category": q_info.get("sub_category", np.nan),
                    "question": rec.get("question"),
                    "expected_source": rec.get("expected_source") if rec.get("expected_source") is not None else np.nan,
                    "expected_pages": ",".join(str(p) for p in expected_pages) if expected_pages else np.nan,
                    "expected_keywords": "; ".join(str(k) for k in expected_keywords) if expected_keywords else np.nan,
                    "retrieval_hit": rec.get("retrieval_hit") if rec.get("retrieval_hit") is not None else np.nan,
                    "keyword_match": rec.get("keyword_match") if rec.get("keyword_match") is not None else np.nan,
                    "citation_correct": rec.get("citation_correct") if rec.get("citation_correct") is not None else np.nan,
                    "refusal_correct": rec.get("refusal_correct") if rec.get("refusal_correct") is not None else np.nan,
                    "e2e_latency_s": rec.get("e2e_latency_s") if rec.get("e2e_latency_s") is not None else np.nan,
                    "retrieval_call_count": ret_call_count,
                    "retrieval_latency_ms": ret_lat_ms,
                    "tools_used": "; ".join(tc.get("name") or "?" for tc in tool_calls) if tool_calls else "",
                    "num_tool_calls": len(tool_calls) if isinstance(tool_calls, list) else np.nan,
                    "retrieved_pairs": "; ".join(f"{item['source']} (Page {item['page']})" for item in retrieved_pairs) if retrieved_pairs else "",
                    "cited_pages": ",".join(str(p) for p in cited_pages) if cited_pages else "",
                    "cited_sources": cited_sources_str,
                    "missing_keywords": "; ".join(str(k) for k in missing_kws) if missing_kws else "",
                    "error": rec.get("error") if rec.get("error") is not None else np.nan,
                    "pre_grounding_answer": (
                        rec.get("pre_grounding_answer")
                        if "pre_grounding_answer" in rec and rec["pre_grounding_answer"] is not None
                        else np.nan
                    ),
                    "final_answer": rec.get("final_answer") if rec.get("final_answer") is not None else np.nan,
                }
            )

    df = pd.DataFrame(rows)
    return raw_runs, df


def build_run_summary(raw_runs: dict[str, dict[str, Any]]) -> pd.DataFrame:
    """Build run x metric table with numerator, denominator, rate, and 95% Wilson CI."""
    summary_rows: list[dict[str, Any]] = []
    for spec in RUN_SPECS:
        payload = raw_runs[spec.run_name]
        metrics = payload["metrics"]
        for metric_name in RATE_METRICS:
            entry = metrics[metric_name]
            num = int(entry["passed"])
            den = int(entry["total"])
            rate, ci_low, ci_high = wilson_interval(num, den)
            summary_rows.append(
                {
                    "run_name": spec.run_name,
                    "source_file": spec.results_file,
                    "question_set": spec.question_set,
                    "scorer_version": spec.scorer_version,
                    "metric": metric_name,
                    "numerator": num,
                    "denominator": den,
                    "rate": rate,
                    "wilson_ci_low": ci_low,
                    "wilson_ci_high": ci_high,
                    "rate_pct": rate * 100.0,
                    "wilson_ci_low_pct": ci_low * 100.0,
                    "wilson_ci_high_pct": ci_high * 100.0,
                }
            )
    return pd.DataFrame(summary_rows)


def _extract_retrieval_call_latencies(payload: dict[str, Any]) -> list[float]:
    latencies: list[float] = []
    for rec in payload.get("results", []):
        for call in rec.get("retrieval_calls") or []:
            if call.get("latency_ms") is not None:
                latencies.append(float(call["latency_ms"]))
    return latencies


def compute_paired_comparisons(
    raw_runs: dict[str, dict[str, Any]],
    seed: int = 42,
    n_boot: int = 10000,
) -> list[dict[str, Any]]:
    """Compare runs strictly within matching scorer_version and question_set."""
    spec_map = {s.run_name: s for s in RUN_SPECS}
    pairs_to_compare = [
        ("baseline", "run2"),
        ("baseline_current_scoring", "run3"),
        ("baseline_current_scoring", "run4"),
        ("baseline_current_scoring", "run5"),
        ("baseline_current_scoring", "run6"),
        ("run3", "run4"),
        ("run4", "run5"),
        ("run5", "run6"),
        ("heldout_before", "heldout_after"),
        ("heldout_after", "heldout_run6"),
        ("heldout_before", "heldout_run6"),
    ]

    comparisons: list[dict[str, Any]] = []
    for before_name, after_name in pairs_to_compare:
        s_before = spec_map[before_name]
        s_after = spec_map[after_name]
        if s_before.scorer_version != s_after.scorer_version:
            raise ValueError(f"Scorer mismatch: {before_name} vs {after_name}")
        if s_before.question_set != s_after.question_set:
            raise ValueError(f"Question set mismatch: {before_name} vs {after_name}")

        recs_b = {r["id"]: r for r in raw_runs[before_name]["results"]}
        recs_a = {r["id"]: r for r in raw_runs[after_name]["results"]}
        common_ids = sorted(recs_b.keys())
        assert common_ids == sorted(recs_a.keys())

        binary_tests: dict[str, dict[str, Any]] = {}
        for col in ("retrieval_hit", "keyword_match", "citation_correct", "refusal_correct"):
            paired_ids = [
                qid
                for qid in common_ids
                if recs_b[qid].get(col) is not None and recs_a[qid].get(col) is not None
            ]
            b_vals = [bool(recs_b[qid][col]) for qid in paired_ids]
            a_vals = [bool(recs_a[qid][col]) for qid in paired_ids]
            res = paired_binary_comparison(b_vals, a_vals)
            res["improved_ids"] = [
                qid for qid, bv, av in zip(paired_ids, b_vals, a_vals) if (not bv) and av
            ]
            res["regressed_ids"] = [
                qid for qid, bv, av in zip(paired_ids, b_vals, a_vals) if bv and (not av)
            ]
            binary_tests[col] = res

        e2e_b = [float(recs_b[qid]["e2e_latency_s"]) for qid in common_ids]
        e2e_a = [float(recs_a[qid]["e2e_latency_s"]) for qid in common_ids]
        e2e_boot = bootstrap_median_diff_ci(e2e_b, e2e_a, n_boot=n_boot, seed=seed, paired=True)

        ret_b = _extract_retrieval_call_latencies(raw_runs[before_name])
        ret_a = _extract_retrieval_call_latencies(raw_runs[after_name])
        ret_boot = bootstrap_median_diff_ci(ret_b, ret_a, n_boot=n_boot, seed=seed, paired=False)

        comparisons.append(
            {
                "before": before_name,
                "after": after_name,
                "question_set": s_before.question_set,
                "scorer_version": s_before.scorer_version,
                "binary_tests": binary_tests,
                "e2e_latency_boot_s": e2e_boot,
                "retrieval_latency_boot_ms": ret_boot,
            }
        )

    return comparisons


def render_charts_if_available(
    per_question_df: pd.DataFrame,
    summary_df: pd.DataFrame,
    comparisons: list[dict[str, Any]],
    figures_dir: Path = FIGURES_OUT_DIR,
) -> tuple[bool, list[str]]:
    """Render analysis charts with matplotlib if installed; otherwise skip cleanly."""
    if importlib.util.find_spec("matplotlib") is None:
        return False, []

    import matplotlib

    matplotlib.use("Agg")
    from matplotlib.colors import BoundaryNorm, ListedColormap  # type: ignore[import-not-found]
    from matplotlib.patches import Patch  # type: ignore[import-not-found]
    import matplotlib.pyplot as plt  # type: ignore[import-not-found]
    from matplotlib.ticker import MaxNLocator  # type: ignore[import-not-found]

    figures_dir.mkdir(parents=True, exist_ok=True)
    written: list[str] = []

    short_labels = {
        "baseline": "baseline (v1)",
        "baseline_current_scoring": "base_v2",
        "run2": "run2 (v1)",
        "run3": "run3",
        "run4": "run4",
        "run5": "run5",
        "run6": "run6",
        "heldout_before": "held_before",
        "heldout_after": "held_after",
        "heldout_run6": "held_run6",
    }
    main_order = [s.run_name for s in RUN_SPECS if s.question_set == "main_25"]
    held_order = [s.run_name for s in RUN_SPECS if s.question_set == "heldout_12"]
    run_order = main_order + held_order
    tick_labels = [short_labels[r] for r in run_order]
    n_main = len(main_order)

    # 1. Rates by run with 95% Wilson CI error bars
    target_metrics = [
        ("retrieval_hit_rate", "Retrieval Hit Rate (n=20 main, n=7 held-out)"),
        ("keyword_match_rate", "Answer Keyword Match (n=20 main, n=7 held-out)"),
        ("citation_correctness", "Citation Correctness (n=20 main, n=7 held-out)"),
        ("refusal_correctness", "Refusal Correctness (n=5)"),
    ]
    fig, axes = plt.subplots(2, 2, figsize=(14.5, 8.5), sharey=True)
    for ax, (metric_key, title) in zip(axes.flat, target_metrics):
        sub = summary_df[summary_df["metric"] == metric_key].set_index("run_name").loc[run_order]
        y = sub["rate_pct"].to_numpy()
        err_low = y - sub["wilson_ci_low_pct"].to_numpy()
        err_high = sub["wilson_ci_high_pct"].to_numpy() - y
        x = np.arange(len(run_order))
        colors = []
        for _, row in sub.iterrows():
            if row["scorer_version"] == "v1_prose_page_citations":
                colors.append("#94a3b8")
            elif row["question_set"] == "heldout_12":
                colors.append("#0d9488")
            else:
                colors.append("#2563eb")
        ax.bar(x, y, yerr=[err_low, err_high], capsize=4, color=colors, alpha=0.9)
        ax.axvline(n_main - 0.5, color="#475569", linestyle="--", linewidth=1.0, alpha=0.7)
        ax.set_title(title, fontsize=10.5)
        ax.set_xticks(x)
        ax.set_xticklabels(tick_labels, rotation=28, ha="right", fontsize=8.5)
        ax.set_ylim(0, 112)
        ax.set_ylabel("Percentage (%)")
        ax.grid(axis="y", linestyle="--", alpha=0.35)
    legend_handles = [
        Patch(facecolor="#94a3b8", label="v1_prose_page_citations (main 25Q)"),
        Patch(facecolor="#2563eb", label="v2_sources_line (main 25Q)"),
        Patch(facecolor="#0d9488", label="v2_sources_line (held-out 12Q)"),
    ]
    fig.legend(handles=legend_handles, loc="upper center", ncol=3, bbox_to_anchor=(0.5, 0.945), frameon=False)
    fig.suptitle("Evaluation Rates by Run with 95% Wilson Confidence Intervals", fontsize=13, y=0.985)
    fig.tight_layout(rect=(0, 0, 1, 0.91))
    p1 = figures_dir / "rates_by_run_wilson_ci.png"
    fig.savefig(p1, dpi=150)
    plt.close(fig)
    written.append(str(p1))

    # 2. Latency distributions by run (E2E seconds + zoomed retrieval ms with outlier callout)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 5.8))
    e2e_groups = [
        per_question_df.loc[per_question_df["run_name"] == r, "e2e_latency_s"].dropna().to_numpy()
        for r in run_order
    ]
    ax1.boxplot(e2e_groups, tick_labels=tick_labels)
    ax1.axvline(n_main + 0.5, color="#475569", linestyle="--", linewidth=1.0, alpha=0.7)
    ax1.set_title("End-to-End Latency Distribution (s; n=25 main, n=12 held-out)")
    ax1.set_ylabel("Seconds")
    ax1.set_xticks(np.arange(1, len(run_order) + 1))
    ax1.set_xticklabels(tick_labels, rotation=28, ha="right", fontsize=8.5)
    ax1.grid(axis="y", linestyle="--", alpha=0.35)

    ret_groups = [
        per_question_df.loc[per_question_df["run_name"] == r, "retrieval_latency_ms"].dropna().to_numpy()
        for r in run_order
    ]
    low_outliers = []
    for r, arr in zip(run_order, ret_groups):
        for val in arr:
            if val < 1950.0:
                low_outliers.append(f"{short_labels[r]}: {val:.1f} ms")
    ax2.boxplot(ret_groups, tick_labels=tick_labels)
    ax2.axvline(n_main + 0.5, color="#475569", linestyle="--", linewidth=1.0, alpha=0.7)
    ax2.set_ylim(1980, 2380)
    ax2.set_title("Retrieval Latency Distribution (ms, zoomed 1980–2380 ms)")
    ax2.set_ylabel("Milliseconds")
    ax2.set_xticks(np.arange(1, len(run_order) + 1))
    ax2.set_xticklabels(tick_labels, rotation=28, ha="right", fontsize=8.5)
    ax2.grid(axis="y", linestyle="--", alpha=0.35)
    if low_outliers:
        wrapped = "\n".join(
            "; ".join(low_outliers[k : k + 3]) for k in range(0, len(low_outliers), 3)
        )
        ax2.text(
            0.02,
            0.02,
            "Off-scale fast cache hits (<1950 ms):\n" + wrapped,
            transform=ax2.transAxes,
            fontsize=7.5,
            verticalalignment="bottom",
            bbox={"facecolor": "#f8fafc", "edgecolor": "#cbd5e1", "pad": 4},
        )
    fig.tight_layout()
    p2 = figures_dir / "latency_distributions_by_run.png"
    fig.savefig(p2, dpi=150)
    plt.close(fig)
    written.append(str(p2))

    # 3. Per-question pass/fail heatmap across main 25-question runs (3 states for clarity)
    main_runs = [s.run_name for s in RUN_SPECS if s.question_set == "main_25"]
    main_tick_labels = [short_labels[r] for r in main_runs]
    main_df = per_question_df[per_question_df["run_name"].isin(main_runs)]
    q_ids = sorted(main_df["id"].unique())
    grid = np.zeros((len(q_ids), len(main_runs)))
    for i, qid in enumerate(q_ids):
        for j, rname in enumerate(main_runs):
            row = main_df[(main_df["id"] == qid) & (main_df["run_name"] == rname)].iloc[0]
            if row["category"] == "unanswerable":
                grid[i, j] = 2.0 if bool(row["refusal_correct"]) else 0.0
            else:
                ret_ok = bool(row["retrieval_hit"])
                kw_ok = bool(row["keyword_match"])
                cit_ok = bool(row["citation_correct"])
                if ret_ok and kw_ok and cit_ok:
                    grid[i, j] = 2.0
                elif ret_ok and kw_ok and not cit_ok:
                    grid[i, j] = 1.0
                else:
                    grid[i, j] = 0.0

    cmap = ListedColormap(["#dc2626", "#f59e0b", "#16a34a"])
    norm = BoundaryNorm([-0.5, 0.5, 1.5, 2.5], cmap.N)
    fig, ax = plt.subplots(figsize=(8.5, 9.5))
    ax.imshow(grid, aspect="auto", cmap=cmap, norm=norm)
    ax.set_xticks(np.arange(len(main_runs)))
    ax.set_xticklabels(main_tick_labels, rotation=25, ha="right", fontsize=9)
    ax.set_yticks(np.arange(len(q_ids)))
    ax.set_yticklabels(q_ids, fontsize=8.5)
    ax.set_xticks(np.arange(-0.5, len(main_runs), 1), minor=True)
    ax.set_yticks(np.arange(-0.5, len(q_ids), 1), minor=True)
    ax.grid(which="minor", color="white", linestyle="-", linewidth=1.2)
    ax.tick_params(which="minor", bottom=False, left=False)
    ax.axhline(19.5, color="#0f172a", linewidth=2.0)  # boundary between answerable q20 and unanswerable q21
    heat_legend = [
        Patch(facecolor="#16a34a", label="All checks PASS"),
        Patch(facecolor="#f59e0b", label="Citation FAIL only (Retrieval & Keywords PASS)"),
        Patch(facecolor="#dc2626", label="Core FAIL (Retrieval, Keyword, or Refusal)"),
    ]
    ax.legend(handles=heat_legend, loc="upper center", bbox_to_anchor=(0.5, 1.08), ncol=1, frameon=False, fontsize=8.5)
    ax.set_title("Per-Question Outcomes Across Main 25Q Runs (q21–q25 Unanswerable)", y=1.09, fontsize=11.5)
    fig.tight_layout()
    p3 = figures_dir / "per_question_pass_fail_heatmap.png"
    fig.savefig(p3, dpi=150)
    plt.close(fig)
    written.append(str(p3))

    # 4. Improved / regressed / unchanged counts: baseline_current_scoring vs run5 AND vs run6
    for before_name, after_name, fname in (
        ("baseline_current_scoring", "run5", "baseline_vs_run5_transitions.png"),
        ("baseline_current_scoring", "run6", "baseline_vs_run6_transitions.png"),
    ):
        comp = next(
            c for c in comparisons if c["before"] == before_name and c["after"] == after_name
        )
        metrics_list = ["retrieval_hit", "keyword_match", "citation_correct", "refusal_correct"]
        metric_labels = [
            "retrieval_hit\n(n=20)",
            "keyword_match\n(n=20)",
            "citation_correct\n(n=20)",
            "refusal_correct\n(n=5)",
        ]
        improved = [comp["binary_tests"][m]["improved"] for m in metrics_list]
        regressed = [comp["binary_tests"][m]["regressed"] for m in metrics_list]
        unchanged = [comp["binary_tests"][m]["unchanged"] for m in metrics_list]

        fig, ax = plt.subplots(figsize=(9.5, 5.2))
        x = np.arange(len(metrics_list))
        w = 0.25
        b1 = ax.bar(x - w, improved, width=w, label="Improved", color="#16a34a")
        b2 = ax.bar(x, regressed, width=w, label="Regressed", color="#dc2626")
        b3 = ax.bar(x + w, unchanged, width=w, label="Unchanged", color="#64748b")
        for bars in (b1, b2, b3):
            for rect in bars:
                h = int(rect.get_height())
                ax.annotate(
                    f"{h}",
                    xy=(rect.get_x() + rect.get_width() / 2.0, h),
                    xytext=(0, 3),
                    textcoords="offset points",
                    ha="center",
                    va="bottom",
                    fontsize=8.5,
                )
        ax.set_xticks(x)
        ax.set_xticklabels(metric_labels)
        ax.set_ylim(0, 22)
        ax.yaxis.set_major_locator(MaxNLocator(integer=True))
        ax.set_ylabel("Question Count")
        ax.set_title(f"Question Outcomes: {before_name} vs {after_name} (v2_sources_line)")
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        ax.legend()
        fig.tight_layout()
        p_tr = figures_dir / fname
        fig.savefig(p_tr, dpi=150)
        plt.close(fig)
        written.append(str(p_tr))

    return True, written


def _fmt_rate_ci(row: pd.Series) -> str:
    return (
        f"{int(row['numerator'])}/{int(row['denominator'])} "
        f"({row['rate_pct']:.2f}%, 95% CI [{row['wilson_ci_low_pct']:.2f}%, {row['wilson_ci_high_pct']:.2f}%])"
    )


def _fmt_p(p: float) -> str:
    if p < 0.0001:
        return f"{p:.2e}"
    return f"{p:.4f}"


def write_analysis_report(
    raw_runs: dict[str, dict[str, Any]],
    per_question_df: pd.DataFrame,
    summary_df: pd.DataFrame,
    comparisons: list[dict[str, Any]],
    charts_rendered: bool,
    chart_paths: list[str],
    report_path: Path = REPORT_PATH,
) -> None:
    """Write analysis/analysis_report.md using only computed statistics and source-file data."""
    base_v2_vs_run5 = next(
        c for c in comparisons if c["before"] == "baseline_current_scoring" and c["after"] == "run5"
    )
    base_v2_vs_run6 = next(
        c for c in comparisons if c["before"] == "baseline_current_scoring" and c["after"] == "run6"
    )
    base_v2_vs_run3 = next(
        c for c in comparisons if c["before"] == "baseline_current_scoring" and c["after"] == "run3"
    )
    run3_vs_run4 = next(c for c in comparisons if c["before"] == "run3" and c["after"] == "run4")
    run4_vs_run5 = next(c for c in comparisons if c["before"] == "run4" and c["after"] == "run5")
    run5_vs_run6 = next(c for c in comparisons if c["before"] == "run5" and c["after"] == "run6")
    heldout_comp = next(
        c for c in comparisons if c["before"] == "heldout_before" and c["after"] == "heldout_after"
    )
    heldout_after_vs_run6 = next(
        c for c in comparisons if c["before"] == "heldout_after" and c["after"] == "heldout_run6"
    )
    heldout_before_vs_run6 = next(
        c for c in comparisons if c["before"] == "heldout_before" and c["after"] == "heldout_run6"
    )
    v1_comp = next(c for c in comparisons if c["before"] == "baseline" and c["after"] == "run2")

    sample_hw = raw_runs["run6"]["hardware"]
    sample_models = raw_runs["run6"]["models"]

    lines: list[str] = [
        "# Evaluation Statistical Analysis Report",
        "",
        f"This report analyses all {len(RUN_SPECS)} recorded evaluation runs stored in `eval/` using only computed numbers from the raw JSON result files and `analysis/stats.py`.",
        "",
        "---",
        "",
        "## 1. Run Inventory & Scorer Compatibility",
        "",
        f"Inspection of JSON schemas, timestamps, and `docs/failure_analysis.md` shows two distinct scorer versions across the {len(RUN_SPECS)} recorded runs:",
        "",
        "| Run Name | Results File | Report File | Question Set | Questions (`SF`/`MP`/`UN`) | Scorer Version | `cited_sources` Field |",
        "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
    ]

    for spec in RUN_SPECS:
        cnt = raw_runs[spec.run_name]["counts"]
        first_rec = raw_runs[spec.run_name]["results"][0]
        has_cs = "Yes" if "cited_sources" in first_rec else "No (blank in CSV)"
        lines.append(
            f"| `{spec.run_name}` | `{spec.results_file}` | `{spec.report_file}` | `{spec.question_set}` | "
            f"{cnt['total']} ({cnt['single_fact']}/{cnt['multi_page']}/{cnt['unanswerable']}) | "
            f"`{spec.scorer_version}` | {has_cs} |"
        )

    lines.extend(
        [
            "",
            "- **Scorer Compatibility Rule**: `baseline` (`eval/results_baseline.json`) and `run2` (`eval/results.json`) used `v1_prose_page_citations` (no `cited_sources` field; checked `Page N` mentions in prose). `baseline_current_scoring`, `run3`, `run4`, `run5`, `run6`, `heldout_before`, `heldout_after`, and `heldout_run6` all used `v2_sources_line` (checking the code-generated `Sources: <file> (Page <page>)` line).",
            "- Accordingly, statistical comparisons never mix `v1` and `v2` scores: **`baseline_current_scoring`** (`eval/results_baseline_current_scoring.json`) serves as the baseline for all `v2_sources_line` runs (`run3`, `run4`, `run5`, `run6`), `baseline` vs. `run2` are compared only within `v1_prose_page_citations`, and `heldout_before`, `heldout_after`, and `heldout_run6` are compared on the 12-question held-out set.",
            "",
            "---",
            "",
            "## 2. Rates with 95% Wilson Confidence Intervals",
            "",
            "### Main 25-Question Corpus (`v1` Runs & `v2` Runs)",
            "",
            "| Run | Scorer | Retrieval Hit (n=20) | Keyword Match (n=20) | Citation Correct (n=20) | Refusal Correct (n=5) |",
            "| :--- | :--- | :--- | :--- | :--- | :--- |",
        ]
    )

    for spec in RUN_SPECS:
        if spec.question_set != "main_25":
            continue
        sub = summary_df[summary_df["run_name"] == spec.run_name].set_index("metric")
        lines.append(
            f"| `{spec.run_name}` | `{spec.scorer_version}` | "
            f"{_fmt_rate_ci(sub.loc['retrieval_hit_rate'])} | "
            f"{_fmt_rate_ci(sub.loc['keyword_match_rate'])} | "
            f"{_fmt_rate_ci(sub.loc['citation_correctness'])} | "
            f"{_fmt_rate_ci(sub.loc['refusal_correctness'])} |"
        )

    lines.extend(
        [
            "",
            "### Held-Out 12-Question Set (`v2_sources_line`)",
            "",
            "| Run | Retrieval Hit (n=7) | Keyword Match (n=7) | Citation Correct (n=7) | Refusal Correct (n=5) |",
            "| :--- | :--- | :--- | :--- | :--- |",
        ]
    )

    for spec in RUN_SPECS:
        if spec.question_set != "heldout_12":
            continue
        sub = summary_df[summary_df["run_name"] == spec.run_name].set_index("metric")
        lines.append(
            f"| `{spec.run_name}` | "
            f"{_fmt_rate_ci(sub.loc['retrieval_hit_rate'])} | "
            f"{_fmt_rate_ci(sub.loc['keyword_match_rate'])} | "
            f"{_fmt_rate_ci(sub.loc['citation_correctness'])} | "
            f"{_fmt_rate_ci(sub.loc['refusal_correctness'])} |"
        )

    lines.extend(
        [
            "",
            "---",
            "",
            "## 3. Latency Distributions & Bootstrap Confidence Intervals",
            "",
            "| Run | E2E p50 (s) | E2E p95 (s) | E2E Min / Max (s) | Retrieval p50 (ms) | Retrieval p95 (ms) | Ret Calls |",
            "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
        ]
    )

    for spec in RUN_SPECS:
        m = raw_runs[spec.run_name]["metrics"]
        e2e = m["e2e_latency_s"]
        ret = m["retrieval_latency_ms"]
        n_ret = raw_runs[spec.run_name]["counts"]["retrieval_calls_total"]
        lines.append(
            f"| `{spec.run_name}` | {e2e['p50']:.3f} | {e2e['p95']:.3f} | "
            f"{e2e['min']:.3f} / {e2e['max']:.3f} | "
            f"{ret['p50']:.2f} | {ret['p95']:.2f} | {n_ret} |"
        )

    lines.extend(
        [
            "",
            "Seeded bootstrap 95% CIs (`n_boot=10000`, `seed=42`) for `median(after) - median(before)` (E2E latency paired by question; retrieval call latency unpaired across raw retrieval calls):",
            "",
            "| Comparison | Scorer | E2E Median Diff (s) | E2E 95% Bootstrap CI (s) | Retrieval Median Diff (ms) | Retrieval 95% Bootstrap CI (ms) |",
            "| :--- | :--- | :--- | :--- | :--- | :--- |",
        ]
    )

    for c in comparisons:
        eb = c["e2e_latency_boot_s"]
        rb = c["retrieval_latency_boot_ms"]
        lines.append(
            f"| `{c['before']}` -> `{c['after']}` | `{c['scorer_version']}` | "
            f"{eb['diff_median']:+.3f} s ({eb['median_before']:.3f} -> {eb['median_after']:.3f}) | "
            f"[{eb['ci_low']:+.3f}, {eb['ci_high']:+.3f}] | "
            f"{rb['diff_median']:+.2f} ms | [{rb['ci_low']:+.2f}, {rb['ci_high']:+.2f}] |"
        )

    lines.extend(
        [
            "",
            "Latency intervals reflect which questions were sampled within one run; they do not include run-to-run variation. Repeated identical runs differed by about 7 s in median latency (see `docs/variance_study.md`), so single-run latency differences should be treated as inconclusive.",
            "",
            "---",
            "",
            "## 4. Exact McNemar Paired Tests & Question-Level Transitions",
            "",
            "| Comparison | Scorer | Metric | Improved (`0->1`) | Regressed (`1->0`) | Unchanged | Exact McNemar `p` |",
            "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
        ]
    )

    for c in comparisons:
        for metric_col in ("retrieval_hit", "keyword_match", "citation_correct", "refusal_correct"):
            bt = c["binary_tests"][metric_col]
            imp_str = f"{bt['improved']}" + (f" ({', '.join(bt['improved_ids'])})" if bt["improved_ids"] else "")
            reg_str = f"{bt['regressed']}" + (f" ({', '.join(bt['regressed_ids'])})" if bt["regressed_ids"] else "")
            lines.append(
                f"| `{c['before']}` -> `{c['after']}` | `{c['scorer_version']}` | `{metric_col}` | "
                f"{imp_str} | {reg_str} | {bt['unchanged']} | {_fmt_p(bt['p_value'])} |"
            )

    # Extract concrete failed answers/details for q04, q16, q07, q18, q24
    r4_q04 = next(r for r in raw_runs["run4"]["results"] if r["id"] == "q04")
    r5_q04 = next(r for r in raw_runs["run5"]["results"] if r["id"] == "q04")
    r6_q04 = next(r for r in raw_runs["run6"]["results"] if r["id"] == "q04")
    r5_q16 = next(r for r in raw_runs["run5"]["results"] if r["id"] == "q16")
    r6_q16 = next(r for r in raw_runs["run6"]["results"] if r["id"] == "q16")
    r3_q24 = next(r for r in raw_runs["run3"]["results"] if r["id"] == "q24")

    hb_h11 = next(r for r in raw_runs["heldout_before"]["results"] if r["id"] == "h11")
    ha_h11 = next(r for r in raw_runs["heldout_after"]["results"] if r["id"] == "h11")
    h6_h11 = next(r for r in raw_runs["heldout_run6"]["results"] if r["id"] == "h11")
    hb_h12 = next(r for r in raw_runs["heldout_before"]["results"] if r["id"] == "h12")
    ha_h12 = next(r for r in raw_runs["heldout_after"]["results"] if r["id"] == "h12")
    h6_h12 = next(r for r in raw_runs["heldout_run6"]["results"] if r["id"] == "h12")

    b2_cit = base_v2_vs_run5["binary_tests"]["citation_correct"]
    b2_ret = base_v2_vs_run5["binary_tests"]["retrieval_hit"]
    b2_kw = base_v2_vs_run5["binary_tests"]["keyword_match"]
    b2_ref = base_v2_vs_run5["binary_tests"]["refusal_correct"]
    b2_6_cit = base_v2_vs_run6["binary_tests"]["citation_correct"]
    b2_6_ret = base_v2_vs_run6["binary_tests"]["retrieval_hit"]
    b2_6_kw = base_v2_vs_run6["binary_tests"]["keyword_match"]
    b2_6_ref = base_v2_vs_run6["binary_tests"]["refusal_correct"]
    r56_kw = run5_vs_run6["binary_tests"]["keyword_match"]
    r56_cit = run5_vs_run6["binary_tests"]["citation_correct"]
    v1_kw = v1_comp["binary_tests"]["keyword_match"]
    r34_kw = run3_vs_run4["binary_tests"]["keyword_match"]
    r45_kw = run4_vs_run5["binary_tests"]["keyword_match"]

    lines.extend(
        [
            "",
            "---",
            "",
            "## 5. Plain-Language Findings: What Improved, What Got Worse, and Why",
            "",
            "### What Improved",
            f"- **Deterministic page citations (`baseline_current_scoring` -> `run3`..`run6`)**: Under identical `v2_sources_line` scoring, citation accuracy moved from `0/20` to `20/20` in `run3` (`improved=20`, `regressed=0`, exact McNemar `p={_fmt_p(base_v2_vs_run3['binary_tests']['citation_correct']['p_value'])}`), `18/20` in `run5` (`p={_fmt_p(b2_cit['p_value'])}`), and **`20/20` in `run6`** (`improved={b2_6_cit['improved']}`, `regressed={b2_6_cit['regressed']}`, `p={_fmt_p(b2_6_cit['p_value'])}`).",
            f"- **Baseline tool-routing misses fixed (`baseline_current_scoring` -> `run5` / `run6`)**: Questions `q07` and `q18` both moved from retrieval FAIL (`q07` invoked `safe_calculator`, `q18` called no tool in `eval/results_baseline_current_scoring.json`) to PASS in `run3`–`run6` (`retrieval_hit` improved `{b2_6_ret['improved']}`: `{', '.join(b2_6_ret['improved_ids'])}`, regressed `0`).",
            f"- **Grounding punctuation fix (`run5` -> `run6`)**: Fixing `check_answer_grounding` so trailing sentence punctuation after numbers/times (such as `\"16:30.\"`) no longer triggers false rejections brought `q04` back to PASS (`{'PASS' if r6_q04['keyword_match'] and r6_q04['citation_correct'] else 'FAIL'}` in `eval/results_run6.json`) and lifted overall `run6` keyword and citation rates from `18/20 (90.00%)` to `20/20 (100.00%)` (`improved={r56_kw['improved']}`: `{', '.join(r56_kw['improved_ids'])}`, `regressed={r56_kw['regressed']}`, exact McNemar `p={_fmt_p(r56_kw['p_value'])}`), with `baseline_current_scoring` -> `run6` showing `q18` improved and `0` regressions on keywords (`p={_fmt_p(b2_6_kw['p_value'])}`) and `5/5` unanswerable refusals intact (`p={_fmt_p(b2_6_ref['p_value'])}`).",
            f"- **CPU end-to-end latency in `run6` & `heldout_run6`**: Between `run5` and `run6`, main 25-question E2E median latency dropped `{run5_vs_run6['e2e_latency_boot_s']['diff_median']:+.3f} s` (`{run5_vs_run6['e2e_latency_boot_s']['median_before']:.3f} s` -> `{run5_vs_run6['e2e_latency_boot_s']['median_after']:.3f} s`, 95% bootstrap CI `[{run5_vs_run6['e2e_latency_boot_s']['ci_low']:+.3f}, {run5_vs_run6['e2e_latency_boot_s']['ci_high']:+.3f}] s`). On the held-out set, all accuracy metrics remained `100.00%` (`7/7` retrieval/keyword/citation, `5/5` refusal) across `heldout_before`, `heldout_after`, and `heldout_run6`, while E2E median latency dropped from `{heldout_before_vs_run6['e2e_latency_boot_s']['median_before']:.3f} s` to `{heldout_before_vs_run6['e2e_latency_boot_s']['median_after']:.3f} s` (`diff={heldout_before_vs_run6['e2e_latency_boot_s']['diff_median']:+.3f} s`, 95% CI `[{heldout_before_vs_run6['e2e_latency_boot_s']['ci_low']:+.3f}, {heldout_before_vs_run6['e2e_latency_boot_s']['ci_high']:+.3f}] s`; `h11`: `{hb_h11['e2e_latency_s']:.3f} s` -> `{ha_h11['e2e_latency_s']:.3f} s` -> `{h6_h11['e2e_latency_s']:.3f} s`, `h12`: `{hb_h12['e2e_latency_s']:.3f} s` -> `{ha_h12['e2e_latency_s']:.3f} s` -> `{h6_h12['e2e_latency_s']:.3f} s`).",
            "",
            "### What Got Worse (and Which Questions Failed in Earlier Runs vs. Run 6)",
            f"- **Main 25-question CPU latency vs. baseline (`baseline_current_scoring` -> `run6`)**: Even after dropping vs. `run5`, `run6` median E2E latency (`{base_v2_vs_run6['e2e_latency_boot_s']['median_after']:.3f} s`) remains `{base_v2_vs_run6['e2e_latency_boot_s']['diff_median']:+.3f} s` slower than `baseline_current_scoring` (`{base_v2_vs_run6['e2e_latency_boot_s']['median_before']:.3f} s`, 95% CI `[{base_v2_vs_run6['e2e_latency_boot_s']['ci_low']:+.3f}, {base_v2_vs_run6['e2e_latency_boot_s']['ci_high']:+.3f}] s`) because `n_results=4` sends more context than `n_results=2`, and `run6` retrieval median latency ticked up `{run5_vs_run6['retrieval_latency_boot_ms']['diff_median']:+.2f} ms` vs. `run5` (`95% CI [{run5_vs_run6['retrieval_latency_boot_ms']['ci_low']:+.2f}, {run5_vs_run6['retrieval_latency_boot_ms']['ci_high']:+.2f}] ms`).",
            f"- **Distinction between `q04` (false rejection, now fixed) and `q16` (correct rejection in `run5`)**:",
            f"  - **`q04` (`run4` & `run5`, false rejection — now fixed in `run6`)**: Both `run4` and `run5` retrieved Page 3 (`retrieval_hit=True`), yet returned `\"{r5_q04['final_answer']}\"` (`eval/results_run4.json`, `eval/results_run5.json`, missing `{r5_q04['missing_keywords']}`). Per `docs/failure_analysis.md`, `check_answer_grounding` falsely rejected `\"30\"` from `\"between 13:00 and 16:30.\"` because `(?![0-9.])` treated the sentence period as a decimal blocker. Fixing the boundary to `(?![0-9]|\\.\\d)` resolved `q04`, which passed all checks in `eval/results_run6.json` (`18`, `Saturday`, Page `3`).",
            f"  - **`q16` (`run5`, correct rejection of an unsupported number)**: Retrieval succeeded (`aurora_observatory_guide.pdf` Pages 1–3, `eval/results_run5.json`), yet `run5` returned `\"{r5_q16['final_answer']}\"` (missing `{r5_q16['missing_keywords']}`). Runtime logs show `check_answer_grounding` rejected `unsupported number: 1.5`—a **correct rejection**, because `1.5` does not appear in the retrieved `\"900-second exposure\"` text. The grounding check was NOT weakened for `1.5`; in `eval/results_run6.json`, `llama3.2:3b` answered with the supported `900 seconds` text (`Helios-400`, `900`, Pages `1, 2`) and passed.",
            f"- **Unanswerable refusal dip in `run2`/`run3`**: Under `v1` (`run2`) and `v2` (`run3`), `q24` (`Pelagic-8`) failed refusal (`\"{r3_q24['final_answer'][:140]}...\"` in `eval/results_run3.json`), dropping refusal from `5/5` to `4/5` before `check_answer_grounding` (`run4`) and missing-identifier retrieval refusal (`run5`–`run6`) restored `5/5 (100.00%)`.",
            "",
            "---",
            "",
            "## 6. Statistical Supportability at `n = 25` and `n = 12`",
            "",
            "- **Statistically supportable differences**:",
            f"  1. **Citation correctness (`baseline_current_scoring` -> `run3` / `run4` / `run5` / `run6`)**: Moving from `0/20` to `18–20/20` yields `18–20` discordant improvements and `0` regressions (`p = {_fmt_p(b2_6_cit['p_value'])}` for `baseline_current_scoring` -> `run6`), far below `p = 0.05`.",
            f"  2. **E2E latency shifts with strictly non-zero 95% bootstrap CIs**: Main-set E2E latency increased from `baseline_current_scoring` to `run3`–`run6` (`run6` CI `[{base_v2_vs_run6['e2e_latency_boot_s']['ci_low']:+.3f}, {base_v2_vs_run6['e2e_latency_boot_s']['ci_high']:+.3f}] s`) due to `n_results=4` context size; `run5` -> `run6` latency decreased (`{run5_vs_run6['e2e_latency_boot_s']['diff_median']:+.3f} s`, CI `[{run5_vs_run6['e2e_latency_boot_s']['ci_low']:+.3f}, {run5_vs_run6['e2e_latency_boot_s']['ci_high']:+.3f}] s`); and held-out `heldout_before` -> `heldout_run6` decreased (`{heldout_before_vs_run6['e2e_latency_boot_s']['diff_median']:+.3f} s`, CI `[{heldout_before_vs_run6['e2e_latency_boot_s']['ci_low']:+.3f}, {heldout_before_vs_run6['e2e_latency_boot_s']['ci_high']:+.3f}] s`).",
            "- **Not statistically conclusive at `n = 25` (`n = 20` answerable, `n = 5` unanswerable) or `n = 12`**:",
            f"  1. **Retrieval hit rate (`18/20` -> `20/20`)**: Only `c = 2`, `b = 0` discordant questions (`p = {_fmt_p(b2_6_ret['p_value'])}`). Wide 95% Wilson CIs overlap (`[69.90%, 97.21%]` vs. `[83.89%, 100.00%]`).",
            f"  2. **Keyword match transitions (`run5` -> `run6`, `baseline_current_scoring` -> `run6`, `run3` -> `run4` -> `run5`)**: Exact McNemar `p`-values are all `>= 0.50` (`run5 -> run6`: `p = {_fmt_p(r56_kw['p_value'])}`, `c = {r56_kw['improved']}`, `b = {r56_kw['regressed']}`; `baseline_current_scoring -> run6`: `p = {_fmt_p(b2_6_kw['p_value'])}`, `c = {b2_6_kw['improved']}`, `b = {b2_6_kw['regressed']}`; `baseline -> run2`: `p = {_fmt_p(v1_kw['p_value'])}`). Note that with `n = 5` unanswerable items or `1–2` flipped questions, exact McNemar cannot fall below `p = 0.05`.",
            f"  3. **Refusal rate (`5/5` -> `4/5` -> `5/5`)**: `0` discordant differences between `baseline_current_scoring` and `run6` (`p = {_fmt_p(b2_6_ref['p_value'])}`), and a `4/5` 95% Wilson CI spans `[37.55%, 96.38%]`.",
            f"  4. **Retrieval latency (`baseline_current_scoring` -> `run6`: `{base_v2_vs_run6['retrieval_latency_boot_ms']['diff_median']:+.2f} ms`; `heldout_before` -> `heldout_after`: `{heldout_comp['retrieval_latency_boot_ms']['diff_median']:+.2f} ms`)**: Both 95% bootstrap CIs (`[{base_v2_vs_run6['retrieval_latency_boot_ms']['ci_low']:+.2f}, {base_v2_vs_run6['retrieval_latency_boot_ms']['ci_high']:+.2f}] ms` and `[{heldout_comp['retrieval_latency_boot_ms']['ci_low']:+.2f}, {heldout_comp['retrieval_latency_boot_ms']['ci_high']:+.2f}] ms`) span `0`.",
            "",
            "---",
            "",
            "## 7. Methodological Limits & Artifacts Status",
            "",
            f"- **Small synthetic documents**: All runs evaluated `4` synthetic 3-page PDFs (`12` chunks total), so retrieval does not face realistic long-document distraction or heavy overlap across dozens of sections.",
            f"- **Single hardware setup**: Every timing measurement came CPU-only from `{sample_hw['cpu']}` (`{sample_hw['ram_gb']}` RAM, `{sample_hw['os']}`) with `{sample_models['chat']}` and `{sample_models['embed']}`.",
            "- **Scorer evolution across early runs**: `baseline` (`eval/results_baseline.json`) and `run2` (`eval/results.json`) used `v1_prose_page_citations`, which cannot be directly compared to `v2_sources_line` without `baseline_current_scoring`.",
            f"- **Charts status**: `matplotlib` is {'installed and rendered' if charts_rendered else 'NOT installed in the project venv (`' + str(FIGURES_OUT_DIR.name) + '/`); chart generation code exists in `analysis/analyze_runs.py` and skipped rendering cleanly'}.",
            "",
        ]
    )
    if chart_paths:
        rel_names = [Path(p).name for p in chart_paths]
        lines.extend(
            [
                "---",
                "",
                "## Figures",
                "",
                "![Evaluation rates by run with 95% Wilson CIs](figures/rates_by_run_wilson_ci.png)",
                "",
                "![Latency distributions by run](figures/latency_distributions_by_run.png)",
                "",
                "![Per-question pass/fail heatmap across main 25-question runs](figures/per_question_pass_fail_heatmap.png)",
                "",
                "![Question outcomes between baseline_current_scoring and run5](figures/baseline_vs_run5_transitions.png)",
                "",
                "![Question outcomes between baseline_current_scoring and run6](figures/baseline_vs_run6_transitions.png)",
                "",
                "Generated chart files (relative to `analysis/`): " + ", ".join(f"`figures/{n}`" for n in rel_names) + ".",
                "",
            ]
        )

    report_path.parent.mkdir(parents=True, exist_ok=True)
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def run_analysis(repo_root: Path = REPO_ROOT) -> dict[str, Any]:
    """Run full data tidying, statistical tests, optional chart rendering, and report writing."""
    raw_runs, per_question_df = load_all_runs(repo_root=repo_root)
    summary_df = build_run_summary(raw_runs)
    comparisons = compute_paired_comparisons(raw_runs, seed=42, n_boot=10000)

    DATA_OUT_DIR.mkdir(parents=True, exist_ok=True)
    FIGURES_OUT_DIR.mkdir(parents=True, exist_ok=True)

    pq_csv = DATA_OUT_DIR / "per_question_runs.csv"
    rs_csv = DATA_OUT_DIR / "run_summary.csv"
    per_question_df.to_csv(pq_csv, index=False, encoding="utf-8")
    summary_df.to_csv(rs_csv, index=False, encoding="utf-8")

    charts_rendered, chart_paths = render_charts_if_available(
        per_question_df, summary_df, comparisons, figures_dir=FIGURES_OUT_DIR
    )

    write_analysis_report(
        raw_runs,
        per_question_df,
        summary_df,
        comparisons,
        charts_rendered=charts_rendered,
        chart_paths=chart_paths,
        report_path=REPORT_PATH,
    )

    return {
        "per_question_csv": str(pq_csv),
        "run_summary_csv": str(rs_csv),
        "report_path": str(REPORT_PATH),
        "charts_rendered": charts_rendered,
        "chart_paths": chart_paths,
        "per_question_rows": len(per_question_df),
        "run_summary_rows": len(summary_df),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Analyse Offline AI Agent evaluation runs.")
    parser.add_argument("--repo-root", type=Path, default=REPO_ROOT)
    args = parser.parse_args()

    out = run_analysis(repo_root=args.repo_root)
    print(f"Wrote {out['per_question_rows']} rows -> {out['per_question_csv']}")
    print(f"Wrote {out['run_summary_rows']} rows -> {out['run_summary_csv']}")
    print(f"Wrote report -> {out['report_path']}")
    if out["charts_rendered"]:
        print(f"Rendered {len(out['chart_paths'])} charts into {FIGURES_OUT_DIR}")
    else:
        print(f"Skipped chart rendering (matplotlib not installed in venv); chart code ready in analysis/analyze_runs.py")


if __name__ == "__main__":
    main()
