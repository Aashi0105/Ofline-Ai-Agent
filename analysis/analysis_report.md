# Evaluation Statistical Analysis Report

This report analyses all 8 recorded evaluation runs stored in `eval/` using only computed numbers from the raw JSON result files and `analysis/stats.py`.

---

## 1. Run Inventory & Scorer Compatibility

Inspection of JSON schemas, timestamps, and `docs/failure_analysis.md` shows two distinct scorer versions across the 8 recorded runs:

| Run Name | Results File | Report File | Question Set | Questions (`SF`/`MP`/`UN`) | Scorer Version | `cited_sources` Field |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `baseline` | `eval/results_baseline.json` | `docs/eval_results_baseline.md` | `main_25` | 25 (15/5/5) | `v1_prose_page_citations` | No (blank in CSV) |
| `baseline_current_scoring` | `eval/results_baseline_current_scoring.json` | `docs/eval_results_baseline_current_scoring.md` | `main_25` | 25 (15/5/5) | `v2_sources_line` | Yes |
| `run2` | `eval/results.json` | `docs/eval_results.md` | `main_25` | 25 (15/5/5) | `v1_prose_page_citations` | No (blank in CSV) |
| `run3` | `eval/results_run3.json` | `docs/eval_results_run3.md` | `main_25` | 25 (15/5/5) | `v2_sources_line` | Yes |
| `run4` | `eval/results_run4.json` | `docs/eval_results_run4.md` | `main_25` | 25 (15/5/5) | `v2_sources_line` | Yes |
| `run5` | `eval/results_run5.json` | `docs/eval_results_run5.md` | `main_25` | 25 (15/5/5) | `v2_sources_line` | Yes |
| `heldout_before` | `eval/results_heldout_before.json` | `docs/eval_heldout_before.md` | `heldout_12` | 12 (4/3/5) | `v2_sources_line` | Yes |
| `heldout_after` | `eval/results_heldout_after.json` | `docs/eval_heldout_after.md` | `heldout_12` | 12 (4/3/5) | `v2_sources_line` | Yes |

- **Scorer Compatibility Rule**: `baseline` (`eval/results_baseline.json`) and `run2` (`eval/results.json`) used `v1_prose_page_citations` (no `cited_sources` field; checked `Page N` mentions in prose). `baseline_current_scoring`, `run3`, `run4`, `run5`, `heldout_before`, and `heldout_after` all used `v2_sources_line` (checking the code-generated `Sources: <file> (Page <page>)` line).
- Accordingly, statistical comparisons never mix `v1` and `v2` scores: **`baseline_current_scoring`** (`eval/results_baseline_current_scoring.json`) serves as the baseline for all `v2_sources_line` runs (`run3`, `run4`, `run5`), `baseline` vs. `run2` are compared only within `v1_prose_page_citations`, and `heldout_before` vs. `heldout_after` are compared on the 12-question held-out set.

---

## 2. Rates with 95% Wilson Confidence Intervals

### Main 25-Question Corpus (`v1` Runs & `v2` Runs)

| Run | Scorer | Retrieval Hit (n=20) | Keyword Match (n=20) | Citation Correct (n=20) | Refusal Correct (n=5) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `baseline` | `v1_prose_page_citations` | 18/20 (90.00%, 95% CI [69.90%, 97.21%]) | 18/20 (90.00%, 95% CI [69.90%, 97.21%]) | 0/20 (0.00%, 95% CI [0.00%, 16.11%]) | 5/5 (100.00%, 95% CI [56.55%, 100.00%]) |
| `baseline_current_scoring` | `v2_sources_line` | 18/20 (90.00%, 95% CI [69.90%, 97.21%]) | 19/20 (95.00%, 95% CI [76.39%, 99.11%]) | 0/20 (0.00%, 95% CI [0.00%, 16.11%]) | 5/5 (100.00%, 95% CI [56.55%, 100.00%]) |
| `run2` | `v1_prose_page_citations` | 20/20 (100.00%, 95% CI [83.89%, 100.00%]) | 20/20 (100.00%, 95% CI [83.89%, 100.00%]) | 0/20 (0.00%, 95% CI [0.00%, 16.11%]) | 4/5 (80.00%, 95% CI [37.55%, 96.38%]) |
| `run3` | `v2_sources_line` | 20/20 (100.00%, 95% CI [83.89%, 100.00%]) | 20/20 (100.00%, 95% CI [83.89%, 100.00%]) | 20/20 (100.00%, 95% CI [83.89%, 100.00%]) | 4/5 (80.00%, 95% CI [37.55%, 96.38%]) |
| `run4` | `v2_sources_line` | 20/20 (100.00%, 95% CI [83.89%, 100.00%]) | 19/20 (95.00%, 95% CI [76.39%, 99.11%]) | 19/20 (95.00%, 95% CI [76.39%, 99.11%]) | 5/5 (100.00%, 95% CI [56.55%, 100.00%]) |
| `run5` | `v2_sources_line` | 20/20 (100.00%, 95% CI [83.89%, 100.00%]) | 18/20 (90.00%, 95% CI [69.90%, 97.21%]) | 18/20 (90.00%, 95% CI [69.90%, 97.21%]) | 5/5 (100.00%, 95% CI [56.55%, 100.00%]) |

### Held-Out 12-Question Set (`v2_sources_line`)

| Run | Retrieval Hit (n=7) | Keyword Match (n=7) | Citation Correct (n=7) | Refusal Correct (n=5) |
| :--- | :--- | :--- | :--- | :--- |
| `heldout_before` | 7/7 (100.00%, 95% CI [64.57%, 100.00%]) | 7/7 (100.00%, 95% CI [64.57%, 100.00%]) | 7/7 (100.00%, 95% CI [64.57%, 100.00%]) | 5/5 (100.00%, 95% CI [56.55%, 100.00%]) |
| `heldout_after` | 7/7 (100.00%, 95% CI [64.57%, 100.00%]) | 7/7 (100.00%, 95% CI [64.57%, 100.00%]) | 7/7 (100.00%, 95% CI [64.57%, 100.00%]) | 5/5 (100.00%, 95% CI [56.55%, 100.00%]) |

---

## 3. Latency Distributions & Bootstrap Confidence Intervals

| Run | E2E p50 (s) | E2E p95 (s) | E2E Min / Max (s) | Retrieval p50 (ms) | Retrieval p95 (ms) | Ret Calls |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `baseline` | 14.622 | 20.644 | 1.906 / 27.888 | 2114.47 | 2172.60 | 23 |
| `baseline_current_scoring` | 12.817 | 21.262 | 4.537 / 24.581 | 2122.33 | 2196.15 | 23 |
| `run2` | 22.409 | 28.848 | 16.672 / 31.950 | 2110.75 | 2195.41 | 25 |
| `run3` | 21.470 | 28.564 | 17.248 / 31.560 | 2124.43 | 2206.09 | 25 |
| `run4` | 21.368 | 26.173 | 16.545 / 27.152 | 2079.33 | 2104.55 | 25 |
| `run5` | 24.645 | 31.148 | 6.322 / 32.306 | 2096.94 | 2125.79 | 25 |
| `heldout_before` | 25.821 | 33.691 | 22.294 / 37.820 | 2098.31 | 2115.80 | 12 |
| `heldout_after` | 17.483 | 23.482 | 2.723 / 24.820 | 2115.76 | 2193.47 | 12 |

Seeded bootstrap 95% CIs (`n_boot=10000`, `seed=42`) for `median(after) - median(before)` (E2E latency paired by question; retrieval call latency unpaired across raw retrieval calls):

| Comparison | Scorer | E2E Median Diff (s) | E2E 95% Bootstrap CI (s) | Retrieval Median Diff (ms) | Retrieval 95% Bootstrap CI (ms) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `baseline` -> `run2` | `v1_prose_page_citations` | +7.788 s (14.622 -> 22.409) | [+5.172, +9.540] | -3.72 ms | [-20.76, +16.77] |
| `baseline_current_scoring` -> `run3` | `v2_sources_line` | +8.654 s (12.817 -> 21.470) | [+6.723, +10.491] | +2.10 ms | [-13.53, +21.77] |
| `baseline_current_scoring` -> `run4` | `v2_sources_line` | +8.551 s (12.817 -> 21.368) | [+7.001, +10.349] | -43.00 ms | [-58.98, -26.03] |
| `baseline_current_scoring` -> `run5` | `v2_sources_line` | +11.828 s (12.817 -> 24.645) | [+9.752, +12.765] | -25.39 ms | [-44.04, -6.00] |
| `run3` -> `run4` | `v2_sources_line` | -0.103 s (21.470 -> 21.368) | [-1.528, +1.813] | -45.10 ms | [-60.71, -31.67] |
| `run4` -> `run5` | `v2_sources_line` | +3.277 s (21.368 -> 24.645) | [+0.748, +4.496] | +17.61 ms | [-1.12, +30.78] |
| `heldout_before` -> `heldout_after` | `v2_sources_line` | -8.338 s (25.821 -> 17.483) | [-20.436, -4.418] | +17.45 ms | [-20.54, +39.10] |

---

## 4. Exact McNemar Paired Tests & Question-Level Transitions

| Comparison | Scorer | Metric | Improved (`0->1`) | Regressed (`1->0`) | Unchanged | Exact McNemar `p` |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `baseline` -> `run2` | `v1_prose_page_citations` | `retrieval_hit` | 2 (q14, q18) | 0 | 18 | 0.5000 |
| `baseline` -> `run2` | `v1_prose_page_citations` | `keyword_match` | 2 (q14, q18) | 0 | 18 | 0.5000 |
| `baseline` -> `run2` | `v1_prose_page_citations` | `citation_correct` | 0 | 0 | 20 | 1.0000 |
| `baseline` -> `run2` | `v1_prose_page_citations` | `refusal_correct` | 0 | 1 (q24) | 4 | 1.0000 |
| `baseline_current_scoring` -> `run3` | `v2_sources_line` | `retrieval_hit` | 2 (q07, q18) | 0 | 18 | 0.5000 |
| `baseline_current_scoring` -> `run3` | `v2_sources_line` | `keyword_match` | 1 (q18) | 0 | 19 | 1.0000 |
| `baseline_current_scoring` -> `run3` | `v2_sources_line` | `citation_correct` | 20 (q01, q02, q03, q04, q05, q06, q07, q08, q09, q10, q11, q12, q13, q14, q15, q16, q17, q18, q19, q20) | 0 | 0 | 1.91e-06 |
| `baseline_current_scoring` -> `run3` | `v2_sources_line` | `refusal_correct` | 0 | 1 (q24) | 4 | 1.0000 |
| `baseline_current_scoring` -> `run4` | `v2_sources_line` | `retrieval_hit` | 2 (q07, q18) | 0 | 18 | 0.5000 |
| `baseline_current_scoring` -> `run4` | `v2_sources_line` | `keyword_match` | 1 (q18) | 1 (q04) | 18 | 1.0000 |
| `baseline_current_scoring` -> `run4` | `v2_sources_line` | `citation_correct` | 19 (q01, q02, q03, q05, q06, q07, q08, q09, q10, q11, q12, q13, q14, q15, q16, q17, q18, q19, q20) | 0 | 1 | 3.81e-06 |
| `baseline_current_scoring` -> `run4` | `v2_sources_line` | `refusal_correct` | 0 | 0 | 5 | 1.0000 |
| `baseline_current_scoring` -> `run5` | `v2_sources_line` | `retrieval_hit` | 2 (q07, q18) | 0 | 18 | 0.5000 |
| `baseline_current_scoring` -> `run5` | `v2_sources_line` | `keyword_match` | 1 (q18) | 2 (q04, q16) | 17 | 1.0000 |
| `baseline_current_scoring` -> `run5` | `v2_sources_line` | `citation_correct` | 18 (q01, q02, q03, q05, q06, q07, q08, q09, q10, q11, q12, q13, q14, q15, q17, q18, q19, q20) | 0 | 2 | 7.63e-06 |
| `baseline_current_scoring` -> `run5` | `v2_sources_line` | `refusal_correct` | 0 | 0 | 5 | 1.0000 |
| `run3` -> `run4` | `v2_sources_line` | `retrieval_hit` | 0 | 0 | 20 | 1.0000 |
| `run3` -> `run4` | `v2_sources_line` | `keyword_match` | 0 | 1 (q04) | 19 | 1.0000 |
| `run3` -> `run4` | `v2_sources_line` | `citation_correct` | 0 | 1 (q04) | 19 | 1.0000 |
| `run3` -> `run4` | `v2_sources_line` | `refusal_correct` | 1 (q24) | 0 | 4 | 1.0000 |
| `run4` -> `run5` | `v2_sources_line` | `retrieval_hit` | 0 | 0 | 20 | 1.0000 |
| `run4` -> `run5` | `v2_sources_line` | `keyword_match` | 0 | 1 (q16) | 19 | 1.0000 |
| `run4` -> `run5` | `v2_sources_line` | `citation_correct` | 0 | 1 (q16) | 19 | 1.0000 |
| `run4` -> `run5` | `v2_sources_line` | `refusal_correct` | 0 | 0 | 5 | 1.0000 |
| `heldout_before` -> `heldout_after` | `v2_sources_line` | `retrieval_hit` | 0 | 0 | 7 | 1.0000 |
| `heldout_before` -> `heldout_after` | `v2_sources_line` | `keyword_match` | 0 | 0 | 7 | 1.0000 |
| `heldout_before` -> `heldout_after` | `v2_sources_line` | `citation_correct` | 0 | 0 | 7 | 1.0000 |
| `heldout_before` -> `heldout_after` | `v2_sources_line` | `refusal_correct` | 0 | 0 | 5 | 1.0000 |

---

## 5. Plain-Language Findings: What Improved, What Got Worse, and Why

### What Improved
- **Deterministic page citations (`baseline_current_scoring` -> `run3` / `run4` / `run5`)**: Under identical `v2_sources_line` scoring, citation accuracy moved from `0/20` to `20/20` in `run3` (`improved=20`, `regressed=0`, exact McNemar `p=1.91e-06`) and `18/20` in `run5` (`improved=18`, `regressed=0`, `p=7.63e-06`).
- **Baseline tool-routing misses fixed (`baseline_current_scoring` -> `run5`)**: Questions `q07` and `q18` both moved from retrieval FAIL (`q07` invoked `safe_calculator`, `q18` called no tool in `eval/results_baseline_current_scoring.json`) to PASS in `run3`–`run5` (`retrieval_hit` improved `2`: `q07, q18`, regressed `0`).
- **Held-out sibling-identifier speedups (`heldout_before` -> `heldout_after`)**: All accuracy metrics stayed at `100.00%` (`7/7` retrieval/keyword/citation, `5/5` refusal), while early missing-identifier refusal cut E2E median latency by `-8.338 s` (`25.821 s` -> `17.483 s`, 95% bootstrap CI `[-20.436, -4.418] s`). On the two sibling-identifier traps, `h11` (`Pelagic-9`) dropped from `28.540 s` to `4.633 s` and `h12` (`Helios-500`) dropped from `27.673 s` to `2.723 s`.

### What Got Worse (and Which Questions Regressed)
- **Main 25-question CPU end-to-end latency (`baseline_current_scoring` -> `run5`)**: Median E2E latency increased by `+11.828 s` (`12.817 s` -> `24.645 s`, 95% bootstrap CI `[+9.752, +12.765] s`—consistent with expanding retrieval from `n_results=2` to `n_results=4`).
- **Keyword match regressions (`baseline_current_scoring` -> `run5`)**: `q18` improved (`1/20`), while **`q04, q16` regressed** (`regressed=2`), bringing keyword match from `19/20 (95.00%)` in `baseline_current_scoring` and `20/20 (100.00%)` in `run3` down to `19/20` in `run4` (`q04` regressed from `run3`, `p=1.0000`) and `18/20` in `run5` (`q16` regressed from `run4`, `p=1.0000`).
  - **`q04` (`run4` & `run5`)**: Both retrieved Page 3 (`retrieval_hit=True`), yet final answer was `"I could not find this in the uploaded documents."` (`eval/results_run4.json`) and `"I could not find this in the uploaded documents."` (`eval/results_run5.json`, missing `['18', 'Saturday']`). Per `docs/failure_analysis.md`, `check_answer_grounding` rejected the draft answer for `unsupported number: 30` because its regex `(?![0-9.])` failed to match `30` inside `"between 13:00 and 16:30."` before the sentence period.
  - **`q16` (`run5`)**: Retrieval succeeded (`aurora_observatory_guide.pdf` Pages 1–3, `eval/results_run5.json`), yet final answer was `"I could not find this in the uploaded documents."` (missing `['Helios-400', '900']`). Runtime logs show `check_answer_grounding` rejected an ungrounded decimal (`unsupported number: 1.5`) when the 3B model generated a number absent from the retrieved `900-second` / `2.4-meter` chunks.
- **Unanswerable refusal dip in `run2`/`run3`**: Under `v1` (`run2`) and `v2` (`run3`), `q24` (`Pelagic-8`) failed refusal (`"The maximum scientific payload weight of the Pelagic-8 glider is not explicitly stated in the provided documents, but the Pelagic-7 glider, ..."` in `eval/results_run3.json`), dropping refusal from `5/5` to `4/5` before `check_answer_grounding` (`run4`) and missing-identifier retrieval refusal (`run5`) restored `5/5 (100.00%)`.

---

## 6. Statistical Supportability at `n = 25` and `n = 12`

- **Statistically supportable differences**:
  1. **Citation correctness (`baseline_current_scoring` -> `run3` / `run4` / `run5`)**: Going from `0/20` to `18–20/20` gives `18–20` discordant improvements and `0` regressions (`p <= 7.63e-06`), far below `p = 0.05` despite `n = 20` answerable questions.
  2. **Main-set E2E CPU slowdown (`baseline_current_scoring` -> `run3` / `run4` / `run5`)**: All three bootstrap 95% CIs lie strictly above `0` (`[+6.723, +10.491] s` in `run3`, `[+9.752, +12.765] s` in `run5`), reflecting real added CPU prompt-processing latency for larger context.
  3. **Held-out E2E median latency reduction (`heldout_before` -> `heldout_after`)**: `-8.338 s` with 95% bootstrap CI `[-20.436, -4.418] s` (does not cross `0`, driven mainly by skipping Turn-2 generation on `h11`/`h12` plus model caching).
- **Not statistically conclusive at `n = 25` (`n = 20` answerable, `n = 5` unanswerable) or `n = 12`**:
  1. **Retrieval hit rate (`18/20` -> `20/20`)**: Only `c = 2`, `b = 0` discordant questions (`p = 0.5000`). Wide 95% Wilson CIs overlap (`[69.90%, 97.21%]` vs. `[83.89%, 100.00%]`).
  2. **Keyword match changes (`baseline_current_scoring` -> `run5`, `baseline` -> `run2`, `run3` -> `run4` -> `run5`)**: Exact McNemar `p`-values are all `>= 0.50` (`b2_kw`: `p = 1.0000`, `baseline -> run2`: `p = 0.5000`, `run3 -> run4`: `p = 1.0000`, `run4 -> run5`: `p = 1.0000`). Note even a `5/0` split under exact McNemar yields `p = 0.0625 > 0.05` (`n = 5` unanswerable is mathematically too small to reach `p < 0.05`).
  3. **Refusal rate (`5/5` -> `4/5` -> `5/5`)**: `0` discordant differences between `baseline_current_scoring` and `run5` (`p = 1.0000`), and a `4/5` 95% Wilson CI spans `[37.55%, 96.38%]`.
  4. **Held-out retrieval latency (`+17.45 ms`)**: 95% bootstrap CI `[-20.54, +39.10] ms` spans `0`.

---

## 7. Methodological Limits & Artifacts Status

- **Small synthetic documents**: All runs evaluated `4` synthetic 3-page PDFs (`12` chunks total), so retrieval does not face realistic long-document distraction or heavy overlap across dozens of sections.
- **Single hardware setup**: Every timing measurement came CPU-only from `Intel(R) Core(TM) Ultra 5 226V (8 cores / 8 threads)` (`15.55 GB` RAM, `Windows 11 (AMD64)`) with `llama3.2:3b` and `nomic-embed-text`.
- **Scorer evolution across early runs**: `baseline` (`eval/results_baseline.json`) and `run2` (`eval/results.json`) used `v1_prose_page_citations`, which cannot be directly compared to `v2_sources_line` without `baseline_current_scoring`.
- **Charts status**: `matplotlib` is installed and rendered.

---

## Figures

![Evaluation rates by run with 95% Wilson CIs](figures/rates_by_run_wilson_ci.png)

![Latency distributions by run](figures/latency_distributions_by_run.png)

![Per-question pass/fail heatmap across main 25-question runs](figures/per_question_pass_fail_heatmap.png)

![Question outcomes between baseline_current_scoring and run5](figures/baseline_vs_run5_transitions.png)

Generated chart files (relative to `analysis/`): `figures/rates_by_run_wilson_ci.png`, `figures/latency_distributions_by_run.png`, `figures/per_question_pass_fail_heatmap.png`, `figures/baseline_vs_run5_transitions.png`.
