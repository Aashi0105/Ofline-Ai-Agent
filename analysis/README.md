# Evaluation Analysis Package

Reusable statistical analysis, tidy CSV builders, report generator, and chart pipeline over the recorded evaluation runs in `eval/`.

## Exact Commands to Re-Run

Use the repository virtual environment Python (no Ollama server required):

```powershell
# Regenerate CSVs, statistical report, and charts (when matplotlib is installed)
.\venv\Scripts\python.exe -m analysis.analyze_runs

# Run the full offline test suite (including analysis/stats unit tests)
.\venv\Scripts\python.exe -m pytest -v
```

## Layout

- `analysis/stats.py` — Pure statistics functions (`wilson_interval`, `exact_mcnemar`, `paired_binary_comparison`, `bootstrap_median_diff_ci`) using the Python standard library, `numpy`, and `pandas` (no `matplotlib` dependency).
- `analysis/analyze_runs.py` — Loads all 10 `eval/results*.json` files and both question sets, exports tidy CSVs, computes same-scorer paired tests (`baseline_current_scoring` as the `v2_sources_line` baseline), writes `analysis/analysis_report.md`, and optionally renders `matplotlib` charts into `analysis/figures/` if `matplotlib` is installed in the active environment.
- `analysis/data/per_question_runs.csv` — One row per `run x question` (`211` rows total: `7 x 25` main + `3 x 12` held-out), preserving absent values as blanks without imputation.
- `analysis/data/run_summary.csv` — One row per `run x metric` (`100` rows total) with numerator, denominator, rate, and 95% Wilson confidence interval.
- `analysis/analysis_report.md` — Plain-language statistical summary traced to each source file.
- `analysis/figures/` — Target directory for charts (`rates_by_run_wilson_ci.png`, `latency_distributions_by_run.png`, `per_question_pass_fail_heatmap.png`, `baseline_vs_run5_transitions.png`) when `matplotlib` is available.

## Scorer Versions Used Across Runs

| Scorer Version | Runs | Notes |
| :--- | :--- | :--- |
| `v1_prose_page_citations` | `baseline`, `run2` | Scored prose `Page N` mentions; `cited_sources` key absent from per-question records. |
| `v2_sources_line` | `baseline_current_scoring`, `run3`, `run4`, `run5`, `run6`, `heldout_before`, `heldout_after`, `heldout_run6` | Current `eval/run_eval.py` scorer; parses code-generated `Sources:` line and populates `cited_sources`. |
