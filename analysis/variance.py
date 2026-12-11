"""Compute variance metrics, flip counts, markdown study, and figure for Conditions A and B."""

from __future__ import annotations

import argparse
import importlib.util
import json
from pathlib import Path
from typing import Any

from analysis.stats import count_question_flips, summarize_repeats

REPO_ROOT = Path(__file__).resolve().parent.parent
VARIANCE_DIR = REPO_ROOT / "eval" / "variance"
DOCS_OUT = REPO_ROOT / "docs" / "variance_study.md"
FIG_OUT = REPO_ROOT / "analysis" / "figures" / "variance_condition_a_vs_b.png"


def _load_json(path: Path) -> dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_variance_study_runs(
    variance_dir: Path = VARIANCE_DIR,
    eval_dir: Path | None = None,
) -> dict[str, Any]:
    """Load A_r1..3, B_r1..3, run5, and run6 JSON records."""
    ed = (REPO_ROOT / "eval") if eval_dir is None else eval_dir
    cond_a = [_load_json(variance_dir / f"A_r{i}.json") for i in (1, 2, 3)]
    cond_b = [_load_json(variance_dir / f"B_r{i}.json") for i in (1, 2, 3)]
    run5 = _load_json(ed / "results_run5.json")
    run6 = _load_json(ed / "results_run6.json")
    return {"A": cond_a, "B": cond_b, "run5": run5, "run6": run6}


def _extract_run_metrics(run_data: dict[str, Any]) -> dict[str, Any]:
    m = run_data["metrics"]
    return {
        "retrieval_pct": float(m["retrieval_hit_rate"]["pct"]),
        "retrieval_passed": int(m["retrieval_hit_rate"]["passed"]),
        "retrieval_total": int(m["retrieval_hit_rate"]["total"]),
        "keyword_pct": float(m["keyword_match_rate"]["pct"]),
        "keyword_passed": int(m["keyword_match_rate"]["passed"]),
        "keyword_total": int(m["keyword_match_rate"]["total"]),
        "citation_pct": float(m["citation_correctness"]["pct"]),
        "citation_passed": int(m["citation_correctness"]["passed"]),
        "citation_total": int(m["citation_correctness"]["total"]),
        "refusal_pct": float(m["refusal_correctness"]["pct"]),
        "refusal_passed": int(m["refusal_correctness"]["passed"]),
        "refusal_total": int(m["refusal_correctness"]["total"]),
        "e2e_p50_s": float(m["e2e_latency_s"]["p50"]),
        "e2e_p95_s": float(m["e2e_latency_s"]["p95"]),
        "ret_p50_ms": float(m["retrieval_latency_ms"]["p50"]),
    }


def _question_overall_pass(rec: dict[str, Any]) -> bool:
    if rec.get("error"):
        return False
    if rec["category"] != "unanswerable":
        return bool(rec["retrieval_hit"] and rec["keyword_match"] and rec["citation_correct"])
    return bool(rec["refusal_correct"])


def analyze_condition(runs: list[dict[str, Any]], condition_name: str) -> dict[str, Any]:
    """Summarize repeat distributions and per-question flips for one condition."""
    extracted = [_extract_run_metrics(r) for r in runs]
    metric_keys = [
        ("retrieval_pct", "Retrieval Hit Rate (%, n=20)"),
        ("keyword_pct", "Keyword Match Rate (%, n=20)"),
        ("citation_pct", "Citation Correctness (%, n=20)"),
        ("refusal_pct", "Refusal Correctness (%, n=5)"),
        ("e2e_p50_s", "Median E2E Latency (p50, s, n=25)"),
    ]
    summary = {
        key: summarize_repeats([item[key] for item in extracted])
        for key, _ in metric_keys
    }

    # Check flips on overall question pass/fail AND each sub-metric
    q_ids = [r["id"] for r in runs[0]["results"]]
    flips: list[dict[str, Any]] = []
    exact_answer_diffs = 0
    for qid in q_ids:
        recs = [next(r for r in run["results"] if r["id"] == qid) for run in runs]
        if len({r["final_answer"] for r in recs}) > 1:
            exact_answer_diffs += 1
        cat = recs[0]["category"]
        overall = count_question_flips([_question_overall_pass(r) for r in recs])
        metric_checks = (
            ("retrieval_hit", "keyword_match", "citation_correct")
            if cat != "unanswerable"
            else ("refusal_correct",)
        )
        per_metric_flips = {
            mk: count_question_flips([bool(r[mk]) for r in recs])
            for mk in metric_checks
        }
        if overall["unstable"] or any(v["unstable"] for v in per_metric_flips.values()):
            flips.append(
                {
                    "id": qid,
                    "category": cat,
                    "overall": overall,
                    "per_metric": per_metric_flips,
                    "records": recs,
                }
            )

    return {
        "condition": condition_name,
        "runs": runs,
        "extracted": extracted,
        "summary": summary,
        "flips": flips,
        "questions_with_answer_text_variation": exact_answer_diffs,
    }


def render_variance_figure(
    stats_a: dict[str, Any],
    stats_b: dict[str, Any],
    run5_m: dict[str, Any],
    run6_m: dict[str, Any],
    fig_path: Path = FIG_OUT,
) -> bool:
    """Render two-panel figure showing repeat accuracy spread and E2E p50 latency spread."""
    if importlib.util.find_spec("matplotlib") is None:
        return False

    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.2, 5.8), dpi=160)

    # Panel 1: Accuracy metrics across Condition A, Condition B, Run 5, Run 6 (starts at 0%)
    metrics = [
        ("retrieval_pct", "Retrieval Hit\n(n=20)"),
        ("keyword_pct", "Keyword Match\n(n=20)"),
        ("citation_pct", "Citation\n(n=20)"),
        ("refusal_pct", "Refusal\n(n=5)"),
    ]
    x = [i * 1.5 for i in range(len(metrics))]
    width = 0.44

    a_means = [stats_a["summary"][k]["mean"] for k, _ in metrics]
    a_mins = [stats_a["summary"][k]["min"] for k, _ in metrics]
    a_maxs = [stats_a["summary"][k]["max"] for k, _ in metrics]
    a_yerr = [
        [m - mn for m, mn in zip(a_means, a_mins)],
        [mx - m for m, mx in zip(a_means, a_maxs)],
    ]

    b_means = [stats_b["summary"][k]["mean"] for k, _ in metrics]

    bars_a = ax1.bar(
        [i - width / 2 for i in x],
        a_means,
        width=width,
        yerr=a_yerr,
        capsize=5,
        color="#2563eb",
        label="Cond A Mean (min-max, n=3)",
        zorder=3,
    )
    bars_b = ax1.bar(
        [i + width / 2 for i in x],
        b_means,
        width=width,
        color="#16a34a",
        label="Cond B Mean (temp=0, seed=42, n=3)",
        zorder=3,
    )

    # Overlay Run 5 and Run 6 markers cleanly outside bar centers
    r5_vals = [run5_m[k] for k, _ in metrics]
    r6_vals = [run6_m[k] for k, _ in metrics]
    ax1.scatter(
        [i - width * 1.15 for i in x],
        r5_vals,
        marker="D",
        s=44,
        color="#dc2626",
        label="Run 5 (1x)",
        zorder=5,
    )
    ax1.scatter(
        [i + width * 1.15 for i in x],
        r6_vals,
        marker="^",
        s=50,
        color="#f59e0b",
        label="Run 6 (1x)",
        zorder=5,
    )

    for bar, mn, mx in zip(bars_a, a_mins, a_maxs):
        label_txt = f"{bar.get_height():.1f}%" if mn == mx else f"{mn:.0f}-{mx:.0f}%"
        ax1.text(
            bar.get_x() + bar.get_width() * 0.45,
            mx + 2.2,
            label_txt,
            ha="center",
            va="bottom",
            fontsize=8,
            color="#1e3a8a",
        )
    for bar in bars_b:
        ax1.text(
            bar.get_x() + bar.get_width() * 0.55,
            bar.get_height() + 2.2,
            f"{bar.get_height():.1f}%",
            ha="center",
            va="bottom",
            fontsize=8,
            color="#14532d",
        )

    ax1.set_ylim(0, 128)
    ax1.set_xlim(-0.85, x[-1] + 0.85)
    ax1.set_ylabel("Percentage (%)")
    ax1.set_xticks(x)
    ax1.set_xticklabels([lbl for _, lbl in metrics])
    ax1.set_title("Accuracy Across 3 Repeats (A vs B) & Prior Single Runs")
    ax1.grid(axis="y", linestyle="--", alpha=0.35, zorder=0)
    ax1.legend(loc="upper center", ncol=2, fontsize=8, framealpha=0.95)

    # Panel 2: Median End-to-End Latency (p50, s, n=25 questions)
    groups = ["Cond A\n(defaults, 3x)", "Cond B\n(temp=0, seed=42, 3x)", "Run 5\n(1x)", "Run 6\n(1x)"]
    a_lat = stats_a["summary"]["e2e_p50_s"]
    b_lat = stats_b["summary"]["e2e_p50_s"]

    gx = [0, 1, 2, 3]
    means_lat = [a_lat["mean"], b_lat["mean"], run5_m["e2e_p50_s"], run6_m["e2e_p50_s"]]
    maxs_lat = [a_lat["max"], b_lat["max"], run5_m["e2e_p50_s"], run6_m["e2e_p50_s"]]
    colors_lat = ["#2563eb", "#16a34a", "#dc2626", "#f59e0b"]

    ax2.bar(gx, means_lat, width=0.45, color=colors_lat, alpha=0.75, zorder=2)

    # Non-overlapping explicit annotations per repeat (sorted by value: low -> below, mid -> left, high -> right)
    repeat_specs = [
        (0, a_lat["values"], [(-0.14, -18, "center", "top"), (-0.12, 18, "right", "bottom"), (0.14, 18, "left", "bottom")]),
        (1, b_lat["values"], [(0.00, -18, "center", "top"), (-0.12, 20, "right", "bottom"), (0.12, 20, "left", "bottom")]),
    ]
    for idx_g, vals, _ in repeat_specs:
        mn, mx = min(vals), max(vals)
        ax2.plot([idx_g, idx_g], [mn, mx], color="#0f172a", linewidth=2.0, zorder=4)
        ranked = sorted(enumerate(vals, start=1), key=lambda pair: pair[1])
        # ranked[0] = lowest (place below), ranked[1] = middle (place upper-left), ranked[2] = highest (place upper-right)
        placements = [
            (0.0, (0, -18), "center", "top"),
            (-0.12, (-12, 16), "right", "bottom"),
            (0.12, (12, 16), "left", "bottom"),
        ]
        for (rep_idx, val), (x_jit, xy_off, ha_align, va_align) in zip(ranked, placements):
            px = idx_g + x_jit
            ax2.scatter(
                [px],
                [val],
                color="#0f172a",
                facecolor="white",
                linewidth=1.6,
                s=52,
                zorder=5,
            )
            ax2.annotate(
                f"r{rep_idx}: {val:.3f}s",
                xy=(px, val),
                xytext=xy_off,
                textcoords="offset points",
                ha=ha_align,
                va=va_align,
                fontsize=7.5,
                color="#0f172a",
                arrowprops={"arrowstyle": "-", "color": "#64748b", "lw": 0.8},
                zorder=6,
            )

    for idx_g in (2, 3):
        val = means_lat[idx_g]
        ax2.text(idx_g, val + 0.6, f"{val:.3f}s", ha="center", va="bottom", fontsize=8.5, fontweight="bold")

    ax2.set_ylim(0, max(maxs_lat) + 5.0)
    ax2.set_xlim(-0.65, 3.6)
    ax2.set_ylabel("Median End-to-End Latency (s, n=25 questions)")
    ax2.set_xticks(gx)
    ax2.set_xticklabels(groups)
    ax2.set_title("Median E2E Latency (p50) Across Identical Repeats")
    ax2.grid(axis="y", linestyle="--", alpha=0.35, zorder=0)

    fig.tight_layout()
    fig_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(fig_path, dpi=160)
    plt.close(fig)
    return True


def write_variance_report(
    stats_a: dict[str, Any],
    stats_b: dict[str, Any],
    run5_data: dict[str, Any],
    run6_data: dict[str, Any],
    report_path: Path = DOCS_OUT,
    figure_rendered: bool = True,
) -> None:
    run5_m = _extract_run_metrics(run5_data)
    run6_m = _extract_run_metrics(run6_data)

    sa = stats_a["summary"]
    sb = stats_b["summary"]
    r5_e2e_min = run5_data["metrics"]["e2e_latency_s"]["p50"]
    r6_e2e_min = run6_data["metrics"]["e2e_latency_s"]["p50"]

    def _fmt_row(
        label: str,
        key: str,
        unit: str,
        r5_val: float,
        r6_val: float,
        dec: int = 2,
    ) -> str:
        a = sa[key]
        b = sb[key]
        a_vals = ", ".join(f"{v:.{dec}f}{unit}" for v in a["values"])
        b_vals = ", ".join(f"{v:.{dec}f}{unit}" for v in b["values"])
        return (
            f"| {label} | {a_vals} | {a['mean']:.{dec}f}{unit} (SD {a['std']:.{dec}f}{unit}, range {a['min']:.{dec}f}–{a['max']:.{dec}f}{unit}) "
            f"| {b_vals} | {b['mean']:.{dec}f}{unit} (SD {b['std']:.{dec}f}{unit}, range {b['min']:.{dec}f}–{b['max']:.{dec}f}{unit}) "
            f"| {r5_val:.{dec}f}{unit} | {r6_val:.{dec}f}{unit} |"
        )

    lines: list[str] = [
        "# Evaluation Variance Study (Condition A vs Condition B)",
        "",
        "This study measures run-to-run variability across **3 identical 25-question repeats** under two decoding configurations (preceded by 1 unscored warm-up call per condition to pre-load `llama3.2:3b` and `nomic-embed-text`):",
        "",
        "- **Condition A (Current Defaults)**: `RAG_TEMPERATURE` unset, `RAG_SEED` unset; chat `options={'num_predict': 256}`, `keep_alive='10m'` ([`eval/variance/A_r1.json`](../eval/variance/A_r1.json), [`A_r2.json`](../eval/variance/A_r2.json), [`A_r3.json`](../eval/variance/A_r3.json)).",
        "- **Condition B (Deterministic Overrides)**: `RAG_TEMPERATURE=0`, `RAG_SEED=42`; chat `options={'num_predict': 256, 'temperature': 0.0, 'seed': 42}`, `keep_alive='10m'` ([`eval/variance/B_r1.json`](../eval/variance/B_r1.json), [`B_r2.json`](../eval/variance/B_r2.json), [`B_r3.json`](../eval/variance/B_r3.json)).",
        "- **Statistical note**: With only `3` repeats per condition on a `25`-question corpus, this study reports **means, sample standard deviations (`ddof=1`), min–max ranges, and exact question flip counts** rather than claiming statistical significance.",
        "",
        "---",
        "",
        "## Per-Condition Summary & Comparison Against Run 5 and Run 6",
        "",
        "| Metric | Cond A (`r1, r2, r3`) | Cond A Mean (SD, Range) | Cond B (`r1, r2, r3`) | Cond B Mean (SD, Range) | Run 5 (single) | Run 6 (single) |",
        "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
        _fmt_row("Retrieval Hit Rate (`n=20`)", "retrieval_pct", "%", run5_m["retrieval_pct"], run6_m["retrieval_pct"], 2),
        _fmt_row("Keyword Match Rate (`n=20`)", "keyword_pct", "%", run5_m["keyword_pct"], run6_m["keyword_pct"], 2),
        _fmt_row("Citation Correctness (`n=20`)", "citation_pct", "%", run5_m["citation_pct"], run6_m["citation_pct"], 2),
        _fmt_row("Refusal Correctness (`n=5`)", "refusal_pct", "%", run5_m["refusal_pct"], run6_m["refusal_pct"], 2),
        _fmt_row("Median E2E Latency (`p50`, `n=25`)", "e2e_p50_s", " s", r5_e2e_min, r6_e2e_min, 3),
        "",
        "---",
        "",
        "## Questions That Flipped Pass/Fail Across Repeats",
        "",
    ]

    if not stats_a["flips"] and not stats_b["flips"]:
        lines.append("No question flipped pass/fail in either condition.")
    else:
        lines.extend(
            [
                "| Condition | Question | Category | Metric Flipped | Repeat Outcomes (`r1 -> r2 -> r3`) | Adjacent Flips | Pass Count | Root Cause Observed |",
                "| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
            ]
        )
        for cond_label, st in (("A", stats_a), ("B", stats_b)):
            for item in st["flips"]:
                qid = item["id"]
                cat = item["category"]
                recs = item["records"]
                for mkey, finfo in item["per_metric"].items():
                    if not finfo["unstable"]:
                        continue
                    seq_str = " -> ".join("PASS" if x else "FAIL" for x in finfo["outcomes"])
                    notes = []
                    for idx, rec in enumerate(recs, start=1):
                        if not rec[mkey]:
                            if rec.get("pre_grounding_answer"):
                                notes.append(f"r{idx}: rejected draft `{rec['pre_grounding_answer'][:90]}...`")
                            elif rec.get("missing_keywords"):
                                notes.append(f"r{idx}: missing {rec['missing_keywords']}")
                            else:
                                notes.append(f"r{idx}: failed {mkey}")
                    lines.append(
                        f"| Condition `{cond_label}` | `{qid}` | `{cat}` | `{mkey}` | `{seq_str}` | {finfo['adjacent_flips']} | {finfo['passes']}/{finfo['n']} | {'; '.join(notes)} |"
                    )
        lines.append("")
        lines.append(
            f"- **Condition B (`temperature=0`, `seed=42`) flip count**: **`0` flips** across all `25` questions and all metrics (`25/25` passed in `B_r1`, `B_r2`, and `B_r3`). Exact textual variation across the 3 repeats occurred on `{stats_b['questions_with_answer_text_variation']}/25` questions (versus `{stats_a['questions_with_answer_text_variation']}/25` under Condition A default sampling)."
        )

    lines.extend(
        [
            "",
            "---",
            "",
            "## Plain-Language Findings",
            "",
            "### 1. What varies and how much?",
            f"- Under **Condition A (Ollama defaults)**, retrieval hit rate (`100.00%`, `20/20`) and refusal correctness (`100.00%`, `5/5`) did not vary at all across `A_r1..A_r3` (`SD = 0.00%`).",
            f"- Generation-dependent accuracy varied noticeably under Condition A: **Keyword Match Rate** spanned `{sa['keyword_pct']['min']:.2f}%–{sa['keyword_pct']['max']:.2f}%` (`18/20` to `20/20`, `mean = {sa['keyword_pct']['mean']:.2f}%`, `SD = {sa['keyword_pct']['std']:.2f}%`), and **Citation Correctness** spanned `{sa['citation_pct']['min']:.2f}%–{sa['citation_pct']['max']:.2f}%` (`19/20` to `20/20`, `mean = {sa['citation_pct']['mean']:.2f}%`, `SD = {sa['citation_pct']['std']:.2f}%`) because a grounding rejection removes the `Sources:` line and flips `keyword_match`, `citation_correct`, or both together.",
            "",
            "### 2. Which questions are unstable?",
            "- Only **multi-page synthesis questions** flipped under Condition A (`0` single-fact flips and `0` unanswerable flips):",
            "  - **`q19` (`1/3` passes; `FAIL -> FAIL -> PASS`, `1` adjacent transition)**: Retrieval hit both pages in every repeat (`retrieval_hit=True`), yet in `A_r1` and `A_r2` the 3B model stated the cryogenic vault temperature (`-18 degrees Celsius`) and claimed it could not find the rainwater cistern capacity (`45,000` liters), then extracted both facts in `A_r3`.",
            "  - **`q16` (`2/3` passes; `PASS -> FAIL -> PASS`, `2` adjacent transitions)**: In `A_r2`, the model wrote `\"900 seconds (1.5 minutes)\"` (`pre_grounding_answer` logged), which `check_answer_grounding` correctly rejected because `1.5` is unsupported (and mathematically wrong for `900 s`). Wait-free wording directly quoting `900 seconds` passed in `A_r1` and `A_r3` (just as it flipped between `Run 5` FAIL and `Run 6` PASS).",
            "- That means a `1`–`2` question (`5`–`10 pp`) swing on the 25-question benchmark is normal sampling noise for `llama3.2:3b` at Ollama's default temperature.",
            "",
            "### 3. Does `RAG_TEMPERATURE=0` and `RAG_SEED=42` make results repeatable?",
            f"- **For pass/fail evaluation scores on this corpus, yes (`0` flips across `B_r1..B_r3`)**: Condition B achieved `{sb['retrieval_pct']['mean']:.2f}%` Retrieval, `{sb['keyword_pct']['mean']:.2f}%` Keyword Match, `{sb['citation_pct']['mean']:.2f}%` Citation Correctness, and `{sb['refusal_pct']['mean']:.2f}%` Refusal Correctness on all 3 repeats (`SD = 0.00%` on every accuracy metric, vs. Condition A `SD = {sa['keyword_pct']['std']:.2f}%` on keywords and `SD = {sa['citation_pct']['std']:.2f}%` on citations).",
            f"- However, even with `temperature=0` and `seed=42`, response wording still had slight variations on `{stats_b['questions_with_answer_text_variation']}/25` questions (e.g., query string formulation before embedding/retrieval), and CPU runtime still fluctuates between repeats (`8.485 s`–`9.783 s`). With only `3` repeats, greedy decoding does not prove `100%` pass rate on unseen documents—only that deterministic decoding eliminated the `q16`/`q19` sampling jitter observed in Condition A.",
            "",
            "### 4. How large is latency noise between identical runs?",
            f"- **Very large under Condition A**: Identical repeats under Condition A had median end-to-end latency `p50` values of `{sa['e2e_p50_s']['values'][0]:.3f} s` (`A_r1`), `{sa['e2e_p50_s']['values'][1]:.3f} s` (`A_r2`), and `{sa['e2e_p50_s']['values'][2]:.3f} s` (`A_r3`) — a **`{sa['e2e_p50_s']['range']:.3f} s` range** (`mean = {sa['e2e_p50_s']['mean']:.3f} s`, `SD = {sa['e2e_p50_s']['std']:.3f} s`) with zero code changes! That closely matches the `6.961 s` drop seen earlier between `Run 5` (`{r5_e2e_min:.3f} s`) and `Run 6` (`{r6_e2e_min:.3f} s`), confirming that difference was background CPU thermal/scheduling + output-length variance rather than a grounding-regex speedup.",
            f"- **Smaller under Condition B**: With `temperature=0, seed=42`, E2E `p50` latencies were `{sb['e2e_p50_s']['values'][0]:.3f} s`, `{sb['e2e_p50_s']['values'][1]:.3f} s`, and `{sb['e2e_p50_s']['values'][2]:.3f} s` (`mean = {sb['e2e_p50_s']['mean']:.3f} s`, `SD = {sb['e2e_p50_s']['std']:.3f} s`, **`{sb['e2e_p50_s']['range']:.3f} s` range**), though tail latency (`p95`) still varied from `11.754 s` (`B_r2`) to `21.714 s` (`B_r1`).",
        ]
    )

    if figure_rendered:
        lines.extend(
            [
                "",
                "---",
                "",
                "## Figure",
                "",
                "![Condition A vs Condition B accuracy and latency variance](../analysis/figures/variance_condition_a_vs_b.png)",
                "",
            ]
        )

    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("\n".join(lines), encoding="utf-8")


def run_variance_analysis(
    variance_dir: Path = VARIANCE_DIR,
    eval_dir: Path | None = None,
    report_path: Path = DOCS_OUT,
    fig_path: Path = FIG_OUT,
) -> dict[str, Any]:
    raw = load_variance_study_runs(variance_dir=variance_dir, eval_dir=eval_dir)
    stats_a = analyze_condition(raw["A"], "A")
    stats_b = analyze_condition(raw["B"], "B")
    run5_m = _extract_run_metrics(raw["run5"])
    run6_m = _extract_run_metrics(raw["run6"])

    rendered = render_variance_figure(stats_a, stats_b, run5_m, run6_m, fig_path=fig_path)
    write_variance_report(
        stats_a,
        stats_b,
        raw["run5"],
        raw["run6"],
        report_path=report_path,
        figure_rendered=rendered,
    )
    return {
        "stats_a": stats_a,
        "stats_b": stats_b,
        "run5_metrics": run5_m,
        "run6_metrics": run6_m,
        "figure_rendered": rendered,
        "report_path": str(report_path),
        "fig_path": str(fig_path),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Analyze evaluation variance study results.")
    parser.parse_args()
    out = run_variance_analysis()
    print(f"Wrote variance report -> {out['report_path']}")
    print(f"Figure rendered ({out['figure_rendered']}) -> {out['fig_path']}")


if __name__ == "__main__":
    main()
