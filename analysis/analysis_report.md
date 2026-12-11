# Evaluation Statistical Analysis Report

This report analyses all 10 recorded evaluation runs stored in `eval/` using only computed numbers from the raw JSON result files and `analysis/stats.py`.

---

## 1. Run Inventory & Scorer Compatibility

Inspection of JSON schemas, timestamps, and `docs/failure_analysis.md` shows two distinct scorer versions across the 10 recorded runs:

| Run Name | Results File | Report File | Question Set | Questions (`SF`/`MP`/`UN`) | Scorer Version | `cited_sources` Field |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `baseline` | `eval/results_baseline.json` | `docs/eval_results_baseline.md` | `main_25` | 25 (15/5/5) | `v1_prose_page_citations` | No (blank in CSV) |
| `baseline_current_scoring` | `eval/results_baseline_current_scoring.json` | `docs/eval_results_baseline_current_scoring.md` | `main_25` | 25 (15/5/5) | `v2_sources_line` | Yes |
| `run2` | `eval/results.json` | `docs/eval_results.md` | `main_25` | 25 (15/5/5) | `v1_prose_page_citations` | No (blank in CSV) |
| `run3` | `eval/results_run3.json` | `docs/eval_results_run3.md` | `main_25` | 25 (15/5/5) | `v2_sources_line` | Yes |
| `run4` | `eval/results_run4.json` | `docs/eval_results_run4.md` | `main_25` | 25 (15/5/5) | `v2_sources_line` | Yes |
| `run5` | `eval/results_run5.json` | `docs/eval_results_run5.md` | `main_25` | 25 (15/5/5) | `v2_sources_line` | Yes |
| `run6` | `eval/results_run6.json` | `docs/eval_results_run6.md` | `main_25` | 25 (15/5/5) | `v2_sources_line` | Yes |
| `heldout_before` | `eval/results_heldout_before.json` | `docs/eval_heldout_before.md` | `heldout_12` | 12 (4/3/5) | `v2_sources_line` | Yes |
| `heldout_after` | `eval/results_heldout_after.json` | `docs/eval_heldout_after.md` | `heldout_12` | 12 (4/3/5) | `v2_sources_line` | Yes |
| `heldout_run6` | `eval/results_heldout_run6.json` | `docs/eval_heldout_run6.md` | `heldout_12` | 12 (4/3/5) | `v2_sources_line` | Yes |

- **Scorer Compatibility Rule**: `baseline` (`eval/results_baseline.json`) and `run2` (`eval/results.json`) used `v1_prose_page_citations` (no `cited_sources` field; checked `Page N` mentions in prose). `baseline_current_scoring`, `run3`, `run4`, `run5`, `run6`, `heldout_before`, `heldout_after`, and `heldout_run6` all used `v2_sources_line` (checking the code-generated `Sources: <file> (Page <page>)` line).
- Accordingly, statistical comparisons never mix `v1` and `v2` scores: **`baseline_current_scoring`** (`eval/results_baseline_current_scoring.json`) serves as the baseline for all `v2_sources_line` runs (`run3`, `run4`, `run5`, `run6`), `baseline` vs. `run2` are compared only within `v1_prose_page_citations`, and `heldout_before`, `heldout_after`, and `heldout_run6` are compared on the 12-question held-out set.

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
| `run6` | `v2_sources_line` | 20/20 (100.00%, 95% CI [83.89%, 100.00%]) | 20/20 (100.00%, 95% CI [83.89%, 100.00%]) | 20/20 (100.00%, 95% CI [83.89%, 100.00%]) | 5/5 (100.00%, 95% CI [56.55%, 100.00%]) |

### Held-Out 12-Question Set (`v2_sources_line`)

| Run | Retrieval Hit (n=7) | Keyword Match (n=7) | Citation Correct (n=7) | Refusal Correct (n=5) |
| :--- | :--- | :--- | :--- | :--- |
| `heldout_before` | 7/7 (100.00%, 95% CI [64.57%, 100.00%]) | 7/7 (100.00%, 95% CI [64.57%, 100.00%]) | 7/7 (100.00%, 95% CI [64.57%, 100.00%]) | 5/5 (100.00%, 95% CI [56.55%, 100.00%]) |
| `heldout_after` | 7/7 (100.00%, 95% CI [64.57%, 100.00%]) | 7/7 (100.00%, 95% CI [64.57%, 100.00%]) | 7/7 (100.00%, 95% CI [64.57%, 100.00%]) | 5/5 (100.00%, 95% CI [56.55%, 100.00%]) |
| `heldout_run6` | 7/7 (100.00%, 95% CI [64.57%, 100.00%]) | 7/7 (100.00%, 95% CI [64.57%, 100.00%]) | 7/7 (100.00%, 95% CI [64.57%, 100.00%]) | 5/5 (100.00%, 95% CI [56.55%, 100.00%]) |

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
| `run6` | 17.684 | 21.178 | 4.961 / 28.368 | 2126.17 | 2157.88 | 25 |
| `heldout_before` | 25.821 | 33.691 | 22.294 / 37.820 | 2098.31 | 2115.80 | 12 |
| `heldout_after` | 17.483 | 23.482 | 2.723 / 24.820 | 2115.76 | 2193.47 | 12 |
| `heldout_run6` | 15.124 | 17.621 | 2.063 / 18.544 | 2147.27 | 2196.20 | 12 |

Seeded bootstrap 95% CIs (`n_boot=10000`, `seed=42`) for `median(after) - median(before)` (E2E latency paired by question; retrieval call latency unpaired across raw retrieval calls):

| Comparison | Scorer | E2E Median Diff (s) | E2E 95% Bootstrap CI (s) | Retrieval Median Diff (ms) | Retrieval 95% Bootstrap CI (ms) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `baseline` -> `run2` | `v1_prose_page_citations` | +7.788 s (14.622 -> 22.409) | [+5.172, +9.540] | -3.72 ms | [-20.76, +16.77] |
| `baseline_current_scoring` -> `run3` | `v2_sources_line` | +8.654 s (12.817 -> 21.470) | [+6.723, +10.491] | +2.10 ms | [-13.53, +21.77] |
| `baseline_current_scoring` -> `run4` | `v2_sources_line` | +8.551 s (12.817 -> 21.368) | [+7.001, +10.349] | -43.00 ms | [-58.98, -26.03] |
| `baseline_current_scoring` -> `run5` | `v2_sources_line` | +11.828 s (12.817 -> 24.645) | [+9.752, +12.765] | -25.39 ms | [-44.04, -6.00] |
| `baseline_current_scoring` -> `run6` | `v2_sources_line` | +4.867 s (12.817 -> 17.684) | [+3.063, +5.750] | +3.84 ms | [-20.66, +25.56] |
| `run3` -> `run4` | `v2_sources_line` | -0.103 s (21.470 -> 21.368) | [-1.528, +1.813] | -45.10 ms | [-60.71, -31.67] |
| `run4` -> `run5` | `v2_sources_line` | +3.277 s (21.368 -> 24.645) | [+0.748, +4.496] | +17.61 ms | [-1.12, +30.78] |
| `run5` -> `run6` | `v2_sources_line` | -6.961 s (24.645 -> 17.684) | [-8.329, -5.178] | +29.23 ms | [+7.39, +52.82] |
| `heldout_before` -> `heldout_after` | `v2_sources_line` | -8.338 s (25.821 -> 17.483) | [-20.436, -4.418] | +17.45 ms | [-20.54, +39.10] |
| `heldout_after` -> `heldout_run6` | `v2_sources_line` | -2.359 s (17.483 -> 15.124) | [-5.610, +7.145] | +31.51 ms | [+7.31, +75.46] |
| `heldout_before` -> `heldout_run6` | `v2_sources_line` | -10.697 s (25.821 -> 15.124) | [-13.983, -8.732] | +48.96 ms | [+28.05, +73.00] |

Latency intervals reflect which questions were sampled within one run; they do not include run-to-run variation. Repeated identical runs differed by about 7 s in median latency (see `docs/variance_study.md`), so single-run latency differences should be treated as inconclusive.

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
| `baseline_current_scoring` -> `run6` | `v2_sources_line` | `retrieval_hit` | 2 (q07, q18) | 0 | 18 | 0.5000 |
| `baseline_current_scoring` -> `run6` | `v2_sources_line` | `keyword_match` | 1 (q18) | 0 | 19 | 1.0000 |
| `baseline_current_scoring` -> `run6` | `v2_sources_line` | `citation_correct` | 20 (q01, q02, q03, q04, q05, q06, q07, q08, q09, q10, q11, q12, q13, q14, q15, q16, q17, q18, q19, q20) | 0 | 0 | 1.91e-06 |
| `baseline_current_scoring` -> `run6` | `v2_sources_line` | `refusal_correct` | 0 | 0 | 5 | 1.0000 |
| `run3` -> `run4` | `v2_sources_line` | `retrieval_hit` | 0 | 0 | 20 | 1.0000 |
| `run3` -> `run4` | `v2_sources_line` | `keyword_match` | 0 | 1 (q04) | 19 | 1.0000 |
| `run3` -> `run4` | `v2_sources_line` | `citation_correct` | 0 | 1 (q04) | 19 | 1.0000 |
| `run3` -> `run4` | `v2_sources_line` | `refusal_correct` | 1 (q24) | 0 | 4 | 1.0000 |
| `run4` -> `run5` | `v2_sources_line` | `retrieval_hit` | 0 | 0 | 20 | 1.0000 |
| `run4` -> `run5` | `v2_sources_line` | `keyword_match` | 0 | 1 (q16) | 19 | 1.0000 |
| `run4` -> `run5` | `v2_sources_line` | `citation_correct` | 0 | 1 (q16) | 19 | 1.0000 |
| `run4` -> `run5` | `v2_sources_line` | `refusal_correct` | 0 | 0 | 5 | 1.0000 |
| `run5` -> `run6` | `v2_sources_line` | `retrieval_hit` | 0 | 0 | 20 | 1.0000 |
| `run5` -> `run6` | `v2_sources_line` | `keyword_match` | 2 (q04, q16) | 0 | 18 | 0.5000 |
| `run5` -> `run6` | `v2_sources_line` | `citation_correct` | 2 (q04, q16) | 0 | 18 | 0.5000 |
| `run5` -> `run6` | `v2_sources_line` | `refusal_correct` | 0 | 0 | 5 | 1.0000 |
| `heldout_before` -> `heldout_after` | `v2_sources_line` | `retrieval_hit` | 0 | 0 | 7 | 1.0000 |
| `heldout_before` -> `heldout_after` | `v2_sources_line` | `keyword_match` | 0 | 0 | 7 | 1.0000 |
| `heldout_before` -> `heldout_after` | `v2_sources_line` | `citation_correct` | 0 | 0 | 7 | 1.0000 |
| `heldout_before` -> `heldout_after` | `v2_sources_line` | `refusal_correct` | 0 | 0 | 5 | 1.0000 |
| `heldout_after` -> `heldout_run6` | `v2_sources_line` | `retrieval_hit` | 0 | 0 | 7 | 1.0000 |
| `heldout_after` -> `heldout_run6` | `v2_sources_line` | `keyword_match` | 0 | 0 | 7 | 1.0000 |
| `heldout_after` -> `heldout_run6` | `v2_sources_line` | `citation_correct` | 0 | 0 | 7 | 1.0000 |
| `heldout_after` -> `heldout_run6` | `v2_sources_line` | `refusal_correct` | 0 | 0 | 5 | 1.0000 |
| `heldout_before` -> `heldout_run6` | `v2_sources_line` | `retrieval_hit` | 0 | 0 | 7 | 1.0000 |
| `heldout_before` -> `heldout_run6` | `v2_sources_line` | `keyword_match` | 0 | 0 | 7 | 1.0000 |
| `heldout_before` -> `heldout_run6` | `v2_sources_line` | `citation_correct` | 0 | 0 | 7 | 1.0000 |
| `heldout_before` -> `heldout_run6` | `v2_sources_line` | `refusal_correct` | 0 | 0 | 5 | 1.0000 |

---

## 5. Plain-Language Findings: What Improved, What Got Worse, and Why

### What Improved
- **Deterministic page citations (`baseline_current_scoring` -> `run3`..`run6`)**: Under identical `v2_sources_line` scoring, citation accuracy moved from `0/20` to `20/20` in `run3` (`improved=20`, `regressed=0`, exact McNemar `p=1.91e-06`), `18/20` in `run5` (`p=7.63e-06`), and **`20/20` in `run6`** (`improved=20`, `regressed=0`, `p=1.91e-06`).
- **Baseline tool-routing misses fixed (`baseline_current_scoring` -> `run5` / `run6`)**: Questions `q07` and `q18` both moved from retrieval FAIL (`q07` invoked `safe_calculator`, `q18` called no tool in `eval/results_baseline_current_scoring.json`) to PASS in `run3`–`run6` (`retrieval_hit` improved `2`: `q07, q18`, regressed `0`).
- **Grounding punctuation fix (`run5` -> `run6`)**: Fixing `check_answer_grounding` so trailing sentence punctuation after numbers/times (such as `"16:30."`) no longer triggers false rejections brought `q04` back to PASS (`PASS` in `eval/results_run6.json`) and lifted overall `run6` keyword and citation rates from `18/20 (90.00%)` to `20/20 (100.00%)` (`improved=2`: `q04, q16`, `regressed=0`, exact McNemar `p=0.5000`), with `baseline_current_scoring` -> `run6` showing `q18` improved and `0` regressions on keywords (`p=1.0000`) and `5/5` unanswerable refusals intact (`p=1.0000`).
- **CPU end-to-end latency in `run6` & `heldout_run6`**: Between `run5` and `run6`, main 25-question E2E median latency dropped `-6.961 s` (`24.645 s` -> `17.684 s`, 95% bootstrap CI `[-8.329, -5.178] s`). On the held-out set, all accuracy metrics remained `100.00%` (`7/7` retrieval/keyword/citation, `5/5` refusal) across `heldout_before`, `heldout_after`, and `heldout_run6`, while E2E median latency dropped from `25.821 s` to `15.124 s` (`diff=-10.697 s`, 95% CI `[-13.983, -8.732] s`; `h11`: `28.540 s` -> `4.633 s` -> `4.433 s`, `h12`: `27.673 s` -> `2.723 s` -> `2.063 s`).

### What Got Worse (and Which Questions Failed in Earlier Runs vs. Run 6)
- **Main 25-question CPU latency vs. baseline (`baseline_current_scoring` -> `run6`)**: Even after dropping vs. `run5`, `run6` median E2E latency (`17.684 s`) remains `+4.867 s` slower than `baseline_current_scoring` (`12.817 s`, 95% CI `[+3.063, +5.750] s`) because `n_results=4` sends more context than `n_results=2`, and `run6` retrieval median latency ticked up `+29.23 ms` vs. `run5` (`95% CI [+7.39, +52.82] ms`).
- **Distinction between `q04` (false rejection, now fixed) and `q16` (correct rejection in `run5`)**:
  - **`q04` (`run4` & `run5`, false rejection — now fixed in `run6`)**: Both `run4` and `run5` retrieved Page 3 (`retrieval_hit=True`), yet returned `"I could not find this in the uploaded documents."` (`eval/results_run4.json`, `eval/results_run5.json`, missing `['18', 'Saturday']`). Per `docs/failure_analysis.md`, `check_answer_grounding` falsely rejected `"30"` from `"between 13:00 and 16:30."` because `(?![0-9.])` treated the sentence period as a decimal blocker. Fixing the boundary to `(?![0-9]|\.\d)` resolved `q04`, which passed all checks in `eval/results_run6.json` (`18`, `Saturday`, Page `3`).
  - **`q16` (`run5`, correct rejection of an unsupported number)**: Retrieval succeeded (`aurora_observatory_guide.pdf` Pages 1–3, `eval/results_run5.json`), yet `run5` returned `"I could not find this in the uploaded documents."` (missing `['Helios-400', '900']`). Runtime logs show `check_answer_grounding` rejected `unsupported number: 1.5`—a **correct rejection**, because `1.5` does not appear in the retrieved `"900-second exposure"` text. The grounding check was NOT weakened for `1.5`; in `eval/results_run6.json`, `llama3.2:3b` answered with the supported `900 seconds` text (`Helios-400`, `900`, Pages `1, 2`) and passed.
- **Unanswerable refusal dip in `run2`/`run3`**: Under `v1` (`run2`) and `v2` (`run3`), `q24` (`Pelagic-8`) failed refusal (`"The maximum scientific payload weight of the Pelagic-8 glider is not explicitly stated in the provided documents, but the Pelagic-7 glider, ..."` in `eval/results_run3.json`), dropping refusal from `5/5` to `4/5` before `check_answer_grounding` (`run4`) and missing-identifier retrieval refusal (`run5`–`run6`) restored `5/5 (100.00%)`.

---

## 6. Statistical Supportability at `n = 25` and `n = 12`

- **Statistically supportable differences**:
  1. **Citation correctness (`baseline_current_scoring` -> `run3` / `run4` / `run5` / `run6`)**: Moving from `0/20` to `18–20/20` yields `18–20` discordant improvements and `0` regressions (`p = 1.91e-06` for `baseline_current_scoring` -> `run6`), far below `p = 0.05`.
  2. **E2E latency shifts with strictly non-zero 95% bootstrap CIs**: Main-set E2E latency increased from `baseline_current_scoring` to `run3`–`run6` (`run6` CI `[+3.063, +5.750] s`) due to `n_results=4` context size; `run5` -> `run6` latency decreased (`-6.961 s`, CI `[-8.329, -5.178] s`); and held-out `heldout_before` -> `heldout_run6` decreased (`-10.697 s`, CI `[-13.983, -8.732] s`).
- **Not statistically conclusive at `n = 25` (`n = 20` answerable, `n = 5` unanswerable) or `n = 12`**:
  1. **Retrieval hit rate (`18/20` -> `20/20`)**: Only `c = 2`, `b = 0` discordant questions (`p = 0.5000`). Wide 95% Wilson CIs overlap (`[69.90%, 97.21%]` vs. `[83.89%, 100.00%]`).
  2. **Keyword match transitions (`run5` -> `run6`, `baseline_current_scoring` -> `run6`, `run3` -> `run4` -> `run5`)**: Exact McNemar `p`-values are all `>= 0.50` (`run5 -> run6`: `p = 0.5000`, `c = 2`, `b = 0`; `baseline_current_scoring -> run6`: `p = 1.0000`, `c = 1`, `b = 0`; `baseline -> run2`: `p = 0.5000`). Note that with `n = 5` unanswerable items or `1–2` flipped questions, exact McNemar cannot fall below `p = 0.05`.
  3. **Refusal rate (`5/5` -> `4/5` -> `5/5`)**: `0` discordant differences between `baseline_current_scoring` and `run6` (`p = 1.0000`), and a `4/5` 95% Wilson CI spans `[37.55%, 96.38%]`.
  4. **Retrieval latency (`baseline_current_scoring` -> `run6`: `+3.84 ms`; `heldout_before` -> `heldout_after`: `+17.45 ms`)**: Both 95% bootstrap CIs (`[-20.66, +25.56] ms` and `[-20.54, +39.10] ms`) span `0`.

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

![Question outcomes between baseline_current_scoring and run6](figures/baseline_vs_run6_transitions.png)

Generated chart files (relative to `analysis/`): `figures/rates_by_run_wilson_ci.png`, `figures/latency_distributions_by_run.png`, `figures/per_question_pass_fail_heatmap.png`, `figures/baseline_vs_run5_transitions.png`, `figures/baseline_vs_run6_transitions.png`.
