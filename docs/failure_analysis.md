# Failure Analysis

This analysis covers every failure across all five recorded evaluation runs:

- Baseline (`docs/eval_results_baseline.md`, `eval/results_baseline.json`): Retrieval `18/20 (90.00%)`, Keywords `18/20 (90.00%)`, Citations `0/20 (0.00%)`, Refusal `5/5 (100.00%)`
- Baseline under Run 3 scorer (`docs/eval_results_baseline_current_scoring.md`, `eval/results_baseline_current_scoring.json`): Retrieval `18/20 (90.00%)`, Keywords `19/20 (95.00%)`, Citations `0/20 (0.00%)`, Refusal `5/5 (100.00%)`
- Run 2 (`docs/eval_results.md`, `eval/results.json`): Retrieval `20/20 (100.00%)`, Keywords `20/20 (100.00%)`, Citations `0/20 (0.00%)`, Refusal `4/5 (80.00%)`
- Run 3 (`docs/eval_results_run3.md`, `eval/results_run3.json`): Retrieval `20/20 (100.00%)`, Keywords `20/20 (100.00%)`, Citations `20/20 (100.00%)`, Refusal `4/5 (80.00%)`
- Run 4 (`docs/eval_results_run4.md`, `eval/results_run4.json`): Retrieval `20/20 (100.00%)`, Keywords `19/20 (95.00%)`, Citations `19/20 (95.00%)`, Refusal `5/5 (100.00%)`

---

## Per-Question Failures

### `q01`–`q20` (Citation failures in Baseline, Baseline-current-scoring, and Run 2)
- **Questions**: All 20 answerable questions (`15` `single_fact` + `5` `multi_page` in `eval/questions.json`).
- **What the agent answered**: In the `18/20` retrieved answers in `eval/results_baseline.json`, `18/20` retrieved answers in `eval/results_baseline_current_scoring.json`, and `20/20` answers in `eval/results.json`, the model stated the facts (for example, `"The elevation of the Aurora Ridge Optical Observatory is 3,420 meters..."` for `q01` in `docs/eval_results_baseline.md` and `docs/eval_results.md`) without including any `Page` number or `Sources:` line.
- **Why it failed**: `other` — prompt non-compliance: the 3B model ignored the system prompt instruction to cite page numbers from tool output (`0/20 (0.00%)` in `docs/eval_results_baseline.md`, `docs/eval_results_baseline_current_scoring.md`, and `docs/eval_results.md`).
- **Category**: **Model-size problem** (with a **code fix**).
- **What to try next**: Keep deterministic code-appended `Sources:` (which fixed citations to `20/20 (100.00%)` in `docs/eval_results_run3.md`) rather than asking a 3B model to copy metadata.

### `q04` (Failed in Run 4; citation-only failure in Baseline / Run 2)
- **Question**: *"How many visitors are allowed per public tour group at Aurora Ridge Optical Observatory, and on which day of the week do tours run?"*
- **What the agent answered**: `"I could not find this in the uploaded documents."` (`eval/results_run4.json`, missing keywords `['18', 'Saturday']`, `citation_correct: false`).
- **Why it failed**: `other` — false rejection by the deterministic grounding check (`logs/agent.log` recorded `Grounding check rejected answer (unsupported number: 30); returning refusal.`). Retrieval succeeded (`aurora_observatory_guide.pdf`, Page `3`, distance `0.177` in `eval/results_run4.json`), and that chunk contains `"between 13:00 and 16:30."`. The number lookahead regex in `tools.py` (`(?![0-9.])`) treated the sentence-ending period in `"16:30."` as a decimal blocker and failed to match `"30"`, so a valid answer referencing `"30"` was overwritten with a refusal.
- **Category**: **Code problem** (grounding regex bug).
- **What to try next**: Change the negative lookahead from `(?![0-9.])` to `(?![0-9]|\.\d)` (so a number before a sentence period matches) and add a regression test for `"16:30."` in `tests/test_grounding.py`.

### `q07` (Failed retrieval in Baseline-current-scoring; citation-only failure in Baseline / Run 2)
- **Question**: *"By what percentage are municipal water desalination pumps throttled during Tier-2 conservation mode on the KelpWare microgrid?"*
- **What the agent answered**: `"The municipal water desalination pumps are throttled by 40% during Tier-2 conservation mode on the KelpWare microgrid."` (`docs/eval_results_baseline_current_scoring.md`, `eval/results_baseline_current_scoring.json`), after calling `safe_calculator` with `"(100 - 60) / 100"` instead of `search_documents`.
- **Why it failed**: `no search tool call` — the model latched onto the word `"percentage"`, invoked `safe_calculator`, and guessed `40%` (`retrieval_hit: false`, `keyword_match: true` by coincidence in `eval/results_baseline_current_scoring.json`).
- **Category**: **Model-size problem**.
- **What to try next**: Keep the tightened tool-routing prompt (which resolved `q07` in Run 2, Run 3, and Run 4) and never count an unretrieved answer as trustworthy.

### `q14` (Failed in Baseline; citation-only failure in Baseline-current-scoring / Run 2)
- **Question**: *"How many days of continuous endurance does the Pelagic-7 lithium-thionyl chloride battery pack provide?"*
- **What the agent answered**: `'{"name":"search_documents",""parameters":{}}'` (`docs/eval_results_baseline.md`, `eval/results_baseline.json`; `tools: []`, `retrieval_hit: false`, `keyword_match: false`, missing `['140']`).
- **Why it failed**: `no search tool call` — the 3B model emitted malformed raw JSON text (`""parameters"`) instead of a valid Ollama `tool_calls` payload, so retrieval never executed.
- **Category**: **Model-size problem**.
- **What to try next**: Keep the clearer system prompt (which triggered `search_documents` cleanly in Run 2, Run 3, and Run 4) or add a fallback parser / retry when model text looks like malformed tool JSON.

### `q18` (Failed in Baseline and Baseline-current-scoring; citation-only failure in Run 2)
- **Question**: *"In the KelpWare Island Microgrid specification, what is the capacity in MW of the offshore tidal turbine array and in which month do divers inspect the mooring shackles?"*
- **What the agent answered**:
  - In `eval/results_baseline.json` (`docs/eval_results_baseline.md`): *"Since you're asking for general knowledge questions or words, I won't use the safe_calculator tool. Instead, I'll provide a direct answer: The offshore tidal turbine array capacity is not specified..."* (`tools: []`, missing `['4.2', 'August']`).
  - In `eval/results_baseline_current_scoring.json` (`docs/eval_results_baseline_current_scoring.md`): emitted a text-only fake JSON block `{"name": "null", "parameters": {"expression": "The offshore tidal turbine array has a capacity of 50 MW, and divers inspect the mooring shackles in January."}}` (`tools: []`, missing `['4.2', 'August']`).
- **Why it failed**: `no search tool call` and `hallucination` (`"50 MW"`, `"January"`). Under the original baseline prompt, the 3B model treated the question as general knowledge or failed tool-call formatting.
- **Category**: **Model-size problem**.
- **What to try next**: Keep the tightened system prompt instructing the model never to answer document/facility questions without `search_documents`, or evaluate a larger model (`7B–8B`).

### `q24` (Failed in Run 2 and Run 3; passed in Baseline and Run 4)
- **Question**: *"What is the maximum scientific payload weight in kilograms and acoustic modem baud rate of the Pelagic-8 glider?"*
- **What the agent answered**:
  - In `eval/results.json` (`docs/eval_results.md`, Run 2): *"The maximum scientific payload weight of the Pelagic-8 glider is not explicitly stated in the provided documents, however the Pelagic-7 glider's maximum payload is 64 kg. The acoustic modem baud rate of the Pelagic-8 glider is not explicitly stated in the provided documents. However, the Pelagic-7 glider's acoustic modem operates at 12.0 kHz."*
  - In `eval/results_run3.json` (`docs/eval_results_run3.md`, Run 3): *"The maximum scientific payload weight of the Pelagic-8 glider is not explicitly stated in the provided documents, but the Pelagic-7 glider, which is similar, has a science bay that carries a pumped CTD sensor... However, the baud rate of the acoustic modem of the Pelagic-8 glider is 12.0 kHz, as stated in the provided documents."*
- **Why it failed**: `hallucination` + `wrong refusal wording`. First, `"not explicitly stated"` did not match `REFUSAL_PATTERNS` in `eval/run_eval.py` (which checks phrases like `"not mentioned"`, `"not stated"`, `"could not find"`). More importantly, the model genuinely hallucinated: `Pelagic-7` was retrieved (`pelagic_glider_handbook.pdf`, Pages 1–3), and the 3B model turned Pelagic-7's `64 kg` air weight and `12.0 kHz` recovery beacon ping into Pelagic-8's payload weight and acoustic modem baud rate.
- **Category**: **Model-size problem** (with a **scoring problem** secondary factor on `"not explicitly stated"`, fixed in Run 4 by the code grounding check catching `Pelagic-8` in `eval/results_run4.json`).
- **What to try next**: Fix the grounding regex bug noted under `q04` while keeping the grounding check active, and consider expanding `REFUSAL_PATTERNS` only if answers truly refuse without hallucinating.

---

## What the numbers do not prove

- **Small test set**: All five runs evaluate only `25` questions (`15` single-fact, `5` multi-page, `5` unanswerable). A single question flips overall answerable accuracy by `5.00 pp` (`1/20`), multi-page accuracy by `20.00 pp` (`1/5`), and unanswerable refusal accuracy by `20.00 pp` (`1/5`).
- **Synthetic short documents**: The corpus in `eval/docs/` consists of `4` synthetic 3-page PDFs (`12` pages / `12` chunks total, `456`–`599` chars per page). Because every page fits in one chunk and topics are cleanly separated, `100%` retrieval in `docs/eval_results.md`, `docs/eval_results_run3.md`, and `docs/eval_results_run4.md` does not prove retrieval works as well on long, noisy, overlapping real-world PDFs.
- **One hardware setup**: Every latency number (`p50` `14.622 s`–`22.409 s`, `p95` `20.644 s`–`28.848 s` end-to-end across `docs/eval_results_baseline.md`, `docs/eval_results.md`, `docs/eval_results_run3.md`, and `docs/eval_results_run4.md`) was measured CPU-only on one `Intel(R) Core(TM) Ultra 5 226V` / `15.55 GB` RAM Windows machine.

---

## Known limitations of the 3B model

- **Cannot reliably self-cite**: `llama3.2:3b` scored `0/20 (0.00%)` on citations whenever asked to write page references itself (`docs/eval_results_baseline.md`, `docs/eval_results_baseline_current_scoring.md`, `docs/eval_results.md`).
- **Inconsistent tool calling without strong prompting**: Left to a looser prompt, it occasionally emitted malformed tool JSON (`q14` in `docs/eval_results_baseline.md`), skipped retrieval (`q18` in `docs/eval_results_baseline.md`), or called the calculator on non-math questions (`q07` in `docs/eval_results_baseline_current_scoring.md`).
- **Entity conflation under near-match retrieval**: When `Pelagic-7` was retrieved for a question about `Pelagic-8` (`q24` in `docs/eval_results.md` and `docs/eval_results_run3.md`), the 3B model mixed specifications between the two names and invented facts (`64 kg` payload, `12.0 kHz` modem baud rate).
- **Sensitivity to prompt/context size on CPU**: Moving from `n_results=2` to `n_results=4` increased end-to-end `p50` latency from `14.622 s` (`docs/eval_results_baseline.md`) to `21.368 s`–`22.409 s` (`docs/eval_results.md`, `docs/eval_results_run3.md`, `docs/eval_results_run4.md`).

---

## What I would do next

1. **Fix the sentence-period number regex in `tools.py`**: Change `(?![0-9.])` to `(?![0-9]|\.\d)` so valid times/numbers at the end of sentences (`"16:30."` in `q04`) pass the grounding check while unsupported terms like `Pelagic-8` (`q24`) are still rejected.
2. **Expand the evaluation corpus**: Add longer multi-page real-world PDFs (`20+` pages, overlapping tables/sections) and at least `50–100` questions so retrieval deduplication, `MAX_CHUNK_CHARS=600`, and `n_results=4` are tested under realistic chunk competition.
3. **Evaluate a 7B–8B local model or GPU-offloaded runtime**: Benchmark `llama3.1:8b` (or GPU inference) on the same harness to measure whether entity grounding (`q24`) improves without relying on deterministic post-checks, and how latency shifts.
