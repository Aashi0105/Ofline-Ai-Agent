# Evaluation Variance Study (Condition A vs Condition B)

This study measures run-to-run variability across **3 identical 25-question repeats** under two decoding configurations (preceded by 1 unscored warm-up call per condition to pre-load `llama3.2:3b` and `nomic-embed-text`):

- **Condition A (Current Defaults)**: `RAG_TEMPERATURE` unset, `RAG_SEED` unset; chat `options={'num_predict': 256}`, `keep_alive='10m'` ([`eval/variance/A_r1.json`](../eval/variance/A_r1.json), [`A_r2.json`](../eval/variance/A_r2.json), [`A_r3.json`](../eval/variance/A_r3.json)).
- **Condition B (Deterministic Overrides)**: `RAG_TEMPERATURE=0`, `RAG_SEED=42`; chat `options={'num_predict': 256, 'temperature': 0.0, 'seed': 42}`, `keep_alive='10m'` ([`eval/variance/B_r1.json`](../eval/variance/B_r1.json), [`B_r2.json`](../eval/variance/B_r2.json), [`B_r3.json`](../eval/variance/B_r3.json)).
- **Statistical note**: With only `3` repeats per condition on a `25`-question corpus, this study reports **means, sample standard deviations (`ddof=1`), min–max ranges, and exact question flip counts** rather than claiming statistical significance.

---

## Per-Condition Summary & Comparison Against Run 5 and Run 6

| Metric | Cond A (`r1, r2, r3`) | Cond A Mean (SD, Range) | Cond B (`r1, r2, r3`) | Cond B Mean (SD, Range) | Run 5 (single) | Run 6 (single) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Retrieval Hit Rate (`n=20`) | 100.00%, 100.00%, 100.00% | 100.00% (SD 0.00%, range 100.00–100.00%) | 100.00%, 100.00%, 100.00% | 100.00% (SD 0.00%, range 100.00–100.00%) | 100.00% | 100.00% |
| Keyword Match Rate (`n=20`) | 95.00%, 90.00%, 100.00% | 95.00% (SD 5.00%, range 90.00–100.00%) | 100.00%, 100.00%, 100.00% | 100.00% (SD 0.00%, range 100.00–100.00%) | 90.00% | 100.00% |
| Citation Correctness (`n=20`) | 100.00%, 95.00%, 100.00% | 98.33% (SD 2.89%, range 95.00–100.00%) | 100.00%, 100.00%, 100.00% | 100.00% (SD 0.00%, range 100.00–100.00%) | 90.00% | 100.00% |
| Refusal Correctness (`n=5`) | 100.00%, 100.00%, 100.00% | 100.00% (SD 0.00%, range 100.00–100.00%) | 100.00%, 100.00%, 100.00% | 100.00% (SD 0.00%, range 100.00–100.00%) | 100.00% | 100.00% |
| Median E2E Latency (`p50`, `n=25`) | 18.942 s, 18.874 s, 12.128 s | 16.648 s (SD 3.915 s, range 12.128–18.942 s) | 9.557 s, 8.485 s, 9.783 s | 9.275 s (SD 0.694 s, range 8.485–9.783 s) | 24.645 s | 17.684 s |

---

## Questions That Flipped Pass/Fail Across Repeats

| Condition | Question | Category | Metric Flipped | Repeat Outcomes (`r1 -> r2 -> r3`) | Adjacent Flips | Pass Count | Root Cause Observed |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Condition `A` | `q16` | `multi_page` | `keyword_match` | `PASS -> FAIL -> PASS` | 2 | 2/3 | r2: rejected draft `The primary spectrograph at the Aurora Ridge Optical Observatory is the Helios-400 spectro...` |
| Condition `A` | `q16` | `multi_page` | `citation_correct` | `PASS -> FAIL -> PASS` | 2 | 2/3 | r2: rejected draft `The primary spectrograph at the Aurora Ridge Optical Observatory is the Helios-400 spectro...` |
| Condition `A` | `q19` | `multi_page` | `keyword_match` | `FAIL -> FAIL -> PASS` | 1 | 1/3 | r1: missing ['45,000']; r2: missing ['45,000'] |

- **Condition B (`temperature=0`, `seed=42`) flip count**: **`0` flips** across all `25` questions and all metrics (`25/25` passed in `B_r1`, `B_r2`, and `B_r3`). Exact textual variation across the 3 repeats occurred on `1/25` questions (versus `20/25` under Condition A default sampling).

---

## Plain-Language Findings

### 1. What varies and how much?
- Under **Condition A (Ollama defaults)**, retrieval hit rate (`100.00%`, `20/20`) and refusal correctness (`100.00%`, `5/5`) did not vary at all across `A_r1..A_r3` (`SD = 0.00%`).
- Generation-dependent accuracy varied noticeably under Condition A: **Keyword Match Rate** spanned `90.00%–100.00%` (`18/20` to `20/20`, `mean = 95.00%`, `SD = 5.00%`), and **Citation Correctness** spanned `95.00%–100.00%` (`19/20` to `20/20`, `mean = 98.33%`, `SD = 2.89%`) because a grounding rejection removes the `Sources:` line and flips `keyword_match`, `citation_correct`, or both together.

### 2. Which questions are unstable?
- Only **multi-page synthesis questions** flipped under Condition A (`0` single-fact flips and `0` unanswerable flips):
  - **`q19` (`1/3` passes; `FAIL -> FAIL -> PASS`, `1` adjacent transition)**: Retrieval hit both pages in every repeat (`retrieval_hit=True`), yet in `A_r1` and `A_r2` the 3B model stated the cryogenic vault temperature (`-18 degrees Celsius`) and claimed it could not find the rainwater cistern capacity (`45,000` liters), then extracted both facts in `A_r3`.
  - **`q16` (`2/3` passes; `PASS -> FAIL -> PASS`, `2` adjacent transitions)**: In `A_r2`, the model wrote `"900 seconds (1.5 minutes)"` (`pre_grounding_answer` logged), which `check_answer_grounding` correctly rejected because `1.5` is unsupported (and mathematically wrong for `900 s`). Wait-free wording directly quoting `900 seconds` passed in `A_r1` and `A_r3` (just as it flipped between `Run 5` FAIL and `Run 6` PASS).
- That means a `1`–`2` question (`5`–`10 pp`) swing on the 25-question benchmark is normal sampling noise for `llama3.2:3b` at Ollama's default temperature.

### 3. Does `RAG_TEMPERATURE=0` and `RAG_SEED=42` make results repeatable?
- **For pass/fail evaluation scores on this corpus, yes (`0` flips across `B_r1..B_r3`)**: Condition B achieved `100.00%` Retrieval, `100.00%` Keyword Match, `100.00%` Citation Correctness, and `100.00%` Refusal Correctness on all 3 repeats (`SD = 0.00%` on every accuracy metric, vs. Condition A `SD = 5.00%` on keywords and `SD = 2.89%` on citations).
- However, even with `temperature=0` and `seed=42`, response wording still had slight variations on `1/25` questions (e.g., query string formulation before embedding/retrieval), and CPU runtime still fluctuates between repeats (`8.485 s`–`9.783 s`). With only `3` repeats, greedy decoding does not prove `100%` pass rate on unseen documents—only that deterministic decoding eliminated the `q16`/`q19` sampling jitter observed in Condition A.

### 4. How large is latency noise between identical runs?
- **Very large under Condition A**: Identical repeats under Condition A had median end-to-end latency `p50` values of `18.942 s` (`A_r1`), `18.874 s` (`A_r2`), and `12.128 s` (`A_r3`) — a **`6.814 s` range** (`mean = 16.648 s`, `SD = 3.915 s`) with zero code changes! That closely matches the `6.961 s` drop seen earlier between `Run 5` (`24.645 s`) and `Run 6` (`17.684 s`), confirming that difference was background CPU thermal/scheduling + output-length variance rather than a grounding-regex speedup.
- **Smaller under Condition B**: With `temperature=0, seed=42`, E2E `p50` latencies were `9.557 s`, `8.485 s`, and `9.783 s` (`mean = 9.275 s`, `SD = 0.694 s`, **`1.298 s` range**), though tail latency (`p95`) still varied from `11.754 s` (`B_r2`) to `21.714 s` (`B_r1`).

---

## Figure

![Condition A vs Condition B accuracy and latency variance](../analysis/figures/variance_condition_a_vs_b.png)
