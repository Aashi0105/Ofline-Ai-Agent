# Offline AI Agent

[![CI](https://github.com/Aashi0105/Ofline-Ai-Agent/actions/workflows/ci.yml/badge.svg)](https://github.com/Aashi0105/Ofline-Ai-Agent/actions/workflows/ci.yml)

1. A 100% local RAG and tool-calling AI agent built with Ollama (`llama3.2:3b`, `nomic-embed-text`), ChromaDB, FastAPI, Next.js, and Streamlit.
2. Running offline guarantees that uploaded PDFs, CSV datasets, embeddings, vector indices, and agent logs never leave localhost or touch cloud APIs.
3. Measured retrieval accuracy, citation correctness, refusal behavior, and CPU latency across all runs are reported in [Results](#results).

---

## Architecture

```mermaid
flowchart TD
    Upload["Document / CSV Upload (Streamlit UI, FastAPI /documents, or CLI)"] --> Chunk["Chunk PDFs in ingest.py (1000 chars, 200 overlap) & Save CSVs to data/uploads/"]
    Chunk --> Embed["Local Embeddings (nomic-embed-text via Ollama)"]
    Embed --> Chroma[("ChromaDB (./chroma_db, squared L2)")]

    Query["User Question"] --> Loop["Agent Loop (llama3.2:3b via Ollama)"]
    Loop --> CalcTool["safe_calculator (AST whitelist)"]
    Loop --> CsvTool["inspect_dataset (safe filename in data/uploads/)"]
    Loop --> SearchTool["search_documents"]

    SearchTool --> Fetch["Fetch Top 10 Vector Candidates from ChromaDB"]
    Fetch --> Filter["Distance Threshold Filter (max_distance <= 0.60)"]
    Filter --> MissingId{"Query Identifier Missing in All Candidates?"}
    MissingId -->|Yes| Refusal["Return: I could not find this in the uploaded documents."]
    MissingId -->|No| Rerank["Deterministic Rerank (vector sim + term overlap + strong identifier match) & Dedup Top 4"]

    Rerank --> Loop
    Loop --> Ground["check_answer_grounding (numbers & named entities in retrieved chunks)"]
    Ground -->|Unsupported term/number| Refusal
    Ground -->|Grounded| Sources["append_sources_to_answer (deterministic Sources: line)"]
```

---

## Results

### Test Setup & Hardware

- **Models**: `llama3.2:3b` (chat/tool calling) and `nomic-embed-text` (embeddings) via local Ollama
- **Hardware (CPU-only inference)**: `Windows 11 (AMD64)`, `Intel(R) Core(TM) Ultra 5 226V` (`8` cores / `8` threads), `15.55 GB` RAM
- **Corpus**: `4` synthetic 3-page PDFs (`12` pages, `12` chunks total)
- **Main Benchmark (`eval/questions.json`)**: `25` questions (`15` single-fact, `5` multi-page, `5` unanswerable)
- **Held-Out Benchmark (`eval/questions_heldout.json`)**: `12` questions (`4` single-fact, `3` multi-page, `5` unanswerable including `2` sibling-identifier traps: `Pelagic-9` and `Helios-500`)

### Main 25-Question Benchmark Across All Runs

| Metric | Baseline | Baseline (Current Scorer) | Run 2 (Retrieval + Prompt) | Run 3 (Deterministic Citations) | Run 4 (Grounding + Latency Safe Defaults) | Run 5 (Top-10 Rerank + Identifier Refusal) | Run 6 (Grounding Punctuation Fix) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Retrieval Hit Rate (Answerable, n=20)** | 18/20 (90.00%) | 18/20 (90.00%) | 20/20 (100.00%) | 20/20 (100.00%) | 20/20 (100.00%) | 20/20 (100.00%) | 20/20 (100.00%) |
| - Single-Fact Retrieval Hit Rate (n=15) | 14/15 (93.33%) | 14/15 (93.33%) | 15/15 (100.00%) | 15/15 (100.00%) | 15/15 (100.00%) | 15/15 (100.00%) | 15/15 (100.00%) |
| - Multi-Page Retrieval Hit Rate (n=5) | 4/5 (80.00%) | 4/5 (80.00%) | 5/5 (100.00%) | 5/5 (100.00%) | 5/5 (100.00%) | 5/5 (100.00%) | 5/5 (100.00%) |
| **Answer Keyword Match Rate (Answerable, n=20)** | 18/20 (90.00%) | 19/20 (95.00%) | 20/20 (100.00%) | 20/20 (100.00%) | 19/20 (95.00%) | 18/20 (90.00%) | 20/20 (100.00%) |
| - Single-Fact Keyword Match Rate (n=15) | 14/15 (93.33%) | 15/15 (100.00%) | 15/15 (100.00%) | 15/15 (100.00%) | 14/15 (93.33%) | 14/15 (93.33%) | 15/15 (100.00%) |
| - Multi-Page Keyword Match Rate (n=5) | 4/5 (80.00%) | 4/5 (80.00%) | 5/5 (100.00%) | 5/5 (100.00%) | 5/5 (100.00%) | 4/5 (80.00%) | 5/5 (100.00%) |
| **Citation Page Correctness (Answerable, n=20)** | 0/20 (0.00%) | 0/20 (0.00%) | 0/20 (0.00%) | 20/20 (100.00%) | 19/20 (95.00%) | 18/20 (90.00%) | 20/20 (100.00%) |
| - Single-Fact Citation Correctness (n=15) | 0/15 (0.00%) | 0/15 (0.00%) | 0/15 (0.00%) | 15/15 (100.00%) | 14/15 (93.33%) | 14/15 (93.33%) | 15/15 (100.00%) |
| - Multi-Page Citation Correctness (n=5) | 0/5 (0.00%) | 0/5 (0.00%) | 0/5 (0.00%) | 5/5 (100.00%) | 5/5 (100.00%) | 4/5 (80.00%) | 5/5 (100.00%) |
| **Refusal Correctness (Unanswerable, n=5)** | 5/5 (100.00%) | 5/5 (100.00%) | 4/5 (80.00%) | 4/5 (80.00%) | 5/5 (100.00%) | 5/5 (100.00%) | 5/5 (100.00%) |
| **Retrieval Latency p50 (calls)** | 2114.47 ms (n=23) | 2122.33 ms (n=23) | 2110.75 ms (n=25) | 2124.43 ms (n=25) | 2079.33 ms (n=25) | 2096.94 ms (n=25) | 2126.17 ms (n=25) |
| **Retrieval Latency p95 (calls)** | 2172.60 ms (n=23) | 2196.15 ms (n=23) | 2195.41 ms (n=25) | 2206.09 ms (n=25) | 2104.55 ms (n=25) | 2125.79 ms (n=25) | 2157.88 ms (n=25) |
| **End-to-End Latency p50 (n=25)** | 14.622 s | 12.817 s | 22.409 s | 21.470 s | 21.368 s | 24.645 s | 17.684 s |
| **End-to-End Latency p95 (n=25)** | 20.644 s | 21.262 s | 28.848 s | 28.564 s | 26.173 s | 31.148 s | 21.178 s |

Caveat: q16 failed in run 5 and passed in run 6 although the code change did not target it, and median end-to-end latency differed by about 7 seconds between runs 5 and 6 with no relevant code change. Model output and timing vary between runs, so differences of one or two questions on a 25-question set are not conclusive. A repeat-run variance study is planned.

Reports: [Baseline](docs/eval_results_baseline.md) (`eval/results_baseline.json`), [Baseline Current Scorer](docs/eval_results_baseline_current_scoring.md) (`eval/results_baseline_current_scoring.json`), [Run 2](docs/eval_results.md) (`eval/results.json`), [Run 3](docs/eval_results_run3.md) (`eval/results_run3.json`), [Run 4](docs/eval_results_run4.md) (`eval/results_run4.json`), [Run 5](docs/eval_results_run5.md) (`eval/results_run5.json`), [Run 6](docs/eval_results_run6.md) (`eval/results_run6.json`).

### Held-Out Set (12 Questions): Before, After Run 5 Changes, and Run 6

| Metric | Held-Out Before | Held-Out After | Held-Out Run 6 |
| :--- | :--- | :--- | :--- |
| **Retrieval Hit Rate (Answerable, n=7)** | 7/7 (100.00%) | 7/7 (100.00%) | 7/7 (100.00%) |
| - Single-Fact Retrieval Hit Rate (n=4) | 4/4 (100.00%) | 4/4 (100.00%) | 4/4 (100.00%) |
| - Multi-Page Retrieval Hit Rate (n=3) | 3/3 (100.00%) | 3/3 (100.00%) | 3/3 (100.00%) |
| **Answer Keyword Match Rate (Answerable, n=7)** | 7/7 (100.00%) | 7/7 (100.00%) | 7/7 (100.00%) |
| - Single-Fact Keyword Match Rate (n=4) | 4/4 (100.00%) | 4/4 (100.00%) | 4/4 (100.00%) |
| - Multi-Page Keyword Match Rate (n=3) | 3/3 (100.00%) | 3/3 (100.00%) | 3/3 (100.00%) |
| **Citation Page Correctness (Answerable, n=7)** | 7/7 (100.00%) | 7/7 (100.00%) | 7/7 (100.00%) |
| - Single-Fact Citation Correctness (n=4) | 4/4 (100.00%) | 4/4 (100.00%) | 4/4 (100.00%) |
| - Multi-Page Citation Correctness (n=3) | 3/3 (100.00%) | 3/3 (100.00%) | 3/3 (100.00%) |
| **Refusal Correctness (Unanswerable, n=5)** | 5/5 (100.00%) | 5/5 (100.00%) | 5/5 (100.00%) |
| **Retrieval Latency p50 (n=12 calls)** | 2098.31 ms | 2115.76 ms | 2147.27 ms |
| **Retrieval Latency p95 (n=12 calls)** | 2115.80 ms | 2193.47 ms | 2196.20 ms |
| **End-to-End Latency p50 (n=12)** | 25.821 s | 17.483 s | 15.124 s |
| **End-to-End Latency p95 (n=12)** | 33.691 s | 23.482 s | 17.621 s |

Reports: [Held-Out Before](docs/eval_heldout_before.md) (`eval/results_heldout_before.json`), [Held-Out After](docs/eval_heldout_after.md) (`eval/results_heldout_after.json`), [Held-Out Run 6](docs/eval_heldout_run6.md) (`eval/results_heldout_run6.json`).

### Run-to-run variance

To measure run-to-run noise across identical configurations, the 25-question benchmark was repeated 3 times (after 1 unscored warm-up call per condition) under **Condition A** (current defaults: `RAG_TEMPERATURE` and `RAG_SEED` unset) and **Condition B** (`RAG_TEMPERATURE=0`, `RAG_SEED=42`; Condition B ran sequentially after Condition A). Detailed per-run JSONs and methodology are in [docs/variance_study.md](docs/variance_study.md).

| Metric | Cond A (`r1, r2, r3`) | Cond A Mean | Cond B (`r1, r2, r3`) | Cond B Mean |
| :--- | :--- | :--- | :--- | :--- |
| **Retrieval Hit Rate (`n=20`)** | 100.00%, 100.00%, 100.00% | 100.00% | 100.00%, 100.00%, 100.00% | 100.00% |
| **Keyword Match Rate (`n=20`)** | 95.00%, 90.00%, 100.00% | 95.00% | 100.00%, 100.00%, 100.00% | 100.00% |
| **Citation Correctness (`n=20`)** | 100.00%, 95.00%, 100.00% | 98.33% | 100.00%, 100.00%, 100.00% | 100.00% |
| **Refusal Correctness (`n=5`)** | 100.00%, 100.00%, 100.00% | 100.00% | 100.00%, 100.00%, 100.00% | 100.00% |
| **Median E2E Latency (`p50`, `n=25`)** | 18.942 s, 18.874 s, 12.128 s | 16.648 s | 9.557 s, 8.485 s, 9.783 s | 9.275 s |

- **Questions that flipped pass/fail across repeats**: Under Condition A, `2` questions flipped (`q16`: `PASS -> FAIL -> PASS` on `keyword_match` and `citation_correct`; `q19`: `FAIL -> FAIL -> PASS` on `keyword_match`). Under Condition B (`RAG_TEMPERATURE=0`, `RAG_SEED=42`), `0` questions flipped (`25/25` passes on all three repeats).
- Identical default-setting runs (Condition A) differed by about 7 s in median end-to-end latency (`12.128 s` to `18.942 s`) and flipped 2 of 25 questions. Setting `temperature=0` with a fixed seed (`RAG_TEMPERATURE=0`, `RAG_SEED=42`) gave 25/25 passes on all three repeats on this set. Because Condition B ran after Condition A, any latency difference between A and B cannot be attributed to temperature alone.
- **Note**: For reproducible evaluation run with `RAG_TEMPERATURE=0` and `RAG_SEED=42`.

![Condition A vs Condition B accuracy and latency variance](analysis/figures/variance_condition_a_vs_b.png)

### What I learned

Detailed per-question failure traces and root-cause categories are documented in [docs/failure_analysis.md](docs/failure_analysis.md).

- **What changed and what deterministically improved**: With `n_results=4`, `0.60` distance filtering, and near-duplicate removal, Retrieval Hit Rate moved from `18/20` in Baseline to `20/20` in Runs 2–6 (and `7/7` in Held-Out Before, After, and Run 6, and `20/20` across all repeats in Conditions A and B) on this 4-PDF synthetic set, and Keyword Match Rate moved from `18/20` (Baseline) / `19/20` (Baseline Current Scorer) to `18/20`–`20/20` across Runs 2–6 and Condition A repeats (`20/20` in Condition B); because differences of one or two questions on a 25-question set are within observed run-to-run variance, those retrieval and keyword differences are not conclusive. Citation Correctness genuinely improved because the `Sources:` line is deterministic output added in code rather than model-generated text, moving from `0/20` in Baseline–Run 2 to `20/20` in Runs 3 and 6 (`19/20` in Run 4, `18/20` in Run 5, `19/20`–`20/20` in Condition A, `20/20` in Condition B, and `7/7` in Held-Out Before, After, and Run 6). Deterministic grounding checks (`Run 4`) and missing-identifier retrieval refusal (`Run 5`) yielded `5/5` Refusal Correctness in Runs 4–6, Held-Out runs, and Conditions A and B (vs. `4/5` in Runs 2–3), though a 1-question refusal difference on `n=5` is not conclusive and single-run latency differences (such as Held-Out `E2E p50` moving across `25.821 s`, `17.483 s`, and `15.124 s`) fall within the run-to-run CPU latency noise observed in Condition A (`12.128 s` to `18.942 s`).
- **What got worse**: Across Runs 2–6, single-run CPU end-to-end `p50` latencies varied from `17.684 s` to `24.645 s` (vs. `14.622 s` in Baseline and `12.817 s` in Baseline Current Scorer), and single-run retrieval `p50` values varied between `2079.33 ms` and `2126.17 ms` on the main set (`2098.31 ms` to `2147.27 ms` held-out), which falls within run-to-run CPU latency noise (Condition A varied from `12.128 s` to `18.942 s` in median E2E latency across identical runs). Separately, strict numeric grounding caused a false rejection on `q04` in Run 4 & Run 5 due to trailing punctuation (`"16:30."` blocking `"30"`, fixed in Run 6), while `q16` in Run 5 (and again in `A_r2`) was a correct rejection of an unsupported number (`"1.5"` vs. `900` seconds in the text), giving 25-question Keyword Match and Citation Correctness scores of `19/20` (Run 4) and `18/20` (Run 5) before both passed in Run 6.
- **What the small 3B model cannot do reliably**: `llama3.2:3b` scored `0/20 (0.00%)` when asked to write page citations itself, emitted occasional malformed tool JSON (`q14`) or wrong/skipped tool calls (`q07`, `q18`) before prompt tightening, hallucinated across near-matching entities (`Pelagic-7` specs attributed to `Pelagic-8` on `q24` in Runs 2–3), and sometimes converted or misstated numbers that failed deterministic grounding (such as `q16` in Run 5, where it wrote `"1.5"` instead of `900` seconds).

---

## Features & Tech Stack

- **100% Offline**: Local inference (`llama3.2:3b`) and embeddings (`nomic-embed-text`) via Ollama at `localhost:11434`; ChromaDB telemetry explicitly disabled (`anonymized_telemetry=False`).
- **Multi-Document Ingestion & Management**: Upload, list, replace (same-filename overwrite without duplicates), and delete individual PDFs via both the Streamlit sidebar (`app.py`) and FastAPI (`/documents`).
- **Reranked Retrieval, Identifier Guardrail & Deterministic Citations**: Fetches top-10 vector candidates, applies `0.60` distance filtering, refuses immediately when query identifiers are absent from all candidates, reranks by vector similarity + term overlap + strong identifier match, deduplicates top 4 chunks, verifies numbers/named entities in code (`check_answer_grounding`), and appends `Sources: <file> (Page <page>), ...`.
- **Sandboxed AST Math & Safe CSV Uploads**: `ast.parse(..., mode='eval')` arithmetic whitelist (`MAX_EXPONENT = 1000`) and path-traversal-safe `inspect_dataset` restricted to filenames inside `data/uploads/`.
- **Three Interfaces**: Next.js App Router + Tailwind UI (`frontend/`), FastAPI REST backend (`api/`), and Streamlit UI (`app.py`).

---

## Setup & Usage

### Prerequisites
1. Install [Ollama](https://ollama.com/) and pull the required local models:
```bash
ollama pull llama3.2:3b
ollama pull nomic-embed-text
```
2. Clone the repo and install Python dependencies:
```bash
git clone https://github.com/Aashi0105/Ofline-Ai-Agent.git
cd Ofline-Ai-Agent
python -m venv venv
# Windows (PowerShell): .\venv\Scripts\activate
# macOS / Linux: source venv/bin/activate
pip install -r requirements.txt
```

### Option A: FastAPI Backend + Next.js Frontend
1. Start the FastAPI server (`http://localhost:8000`):
```bash
uvicorn api.main:app --reload --port 8000
```
2. In a second terminal, start the Next.js frontend (`http://localhost:3000`):
```bash
cd frontend
npm install
npm run dev
```

### Option B: Streamlit Web App
```bash
streamlit run app.py
```

### Option C: CLI Pipeline
```bash
python ingest.py   # ingests data/sample.pdf into ./chroma_db
python agent.py    # runs sample CLI queries
```

---

## Images

Screenshots and a demo GIF will be added.

---

## Tests

Install test dependencies and run the offline pytest suite (no running Ollama server required; `@pytest.mark.integration` tests are skipped by default):

```bash
pip install -r requirements-dev.txt
.\venv\Scripts\python.exe -m pytest -v
```

Latest run (`.\venv\Scripts\python.exe -m pytest -v`): **93 collected — 92 passed, 1 skipped, 0 failed** in `6.38s` (`tests/test_ollama_integration.py::test_ollama_embeddings_and_agent_loop` skipped without `--run-integration`).

To include live Ollama integration tests (`llama3.2:3b` and `nomic-embed-text` running locally):
```bash
.\venv\Scripts\python.exe -m pytest --run-integration
```

---

## Project Structure

```text
Ofline-Ai-Agent/
├── agent.py              # CLI agent loop reusing shared tools
├── app.py                # Streamlit UI with multi-PDF management and safe CSV uploads
├── ingest.py             # PDF chunking (1000 chars, 200 overlap) and ChromaDB ingestion
├── tools.py              # Shared retrieval, top-10 reranking, identifier & grounding checks, AST math, CSV & Sources helpers
├── api/                  # FastAPI backend (/health, /documents, /chat)
├── frontend/             # Next.js App Router + TypeScript + Tailwind UI
├── eval/                 # 4 evaluation PDFs, 25 main + 12 held-out questions, run_eval.py, and JSON result logs
├── docs/                 # Baseline, Runs 2–5, Held-Out Before/After reports, failure_analysis.md & docs/screenshots/
├── tests/                # Pytest unit suite (92 offline tests) + 1 opt-in Ollama integration test
├── requirements.txt      # Runtime dependencies
├── requirements-dev.txt  # Dev/test dependencies (includes pytest)
├── LICENSE               # MIT License (Copyright (c) 2026 Aashi Vora)
└── .github/workflows/ci.yml
```

---

## Limitations

- **Small evaluation sets & short synthetic corpus**: Benchmarks cover `25` main questions and `12` held-out questions across `4` synthetic 3-page PDFs (`12` pages / `12` chunks), so single-question differences (`4–5 pp` overall, `20 pp` on 5-question subsets) are not statistically conclusive and do not represent noisy multi-hundred-page PDFs.
- **Optimistic development benchmarks**: The 25 and 12 evaluation questions were used while developing the pipeline, so their scores are optimistic; a new question set on new documents is planned.
- **3B generator errors vs. retrieval**: Most remaining errors in the variance study came from the 3B generator, not retrieval (retrieval hit rate was `20/20` in every repeat).
- **Small 3B model & CPU-only latency**: `llama3.2:3b` relies on deterministic code guardrails for `Sources:` citations, grounding verification, and missing-identifier refusals; on CPU, single-run median E2E latency across Runs 5–6 (`17.684 s`–`24.645 s` main; `15.124 s`–`17.483 s` held-out) and Conditions A/B (`12.128 s`–`18.942 s` in Condition A, `8.485 s`–`9.783 s` in Condition B) reflects substantial run-to-run CPU variation (`~7 s` spread under identical Condition A defaults).
- **Strict grounding regex sensitivity**: `check_answer_grounding` stops hallucinated numbers/entities; `q04` in `Run 4` and `Run 5` was a false rejection caused by trailing punctuation (`"16:30."` blocking `"30"`, fixed in `Run 6`), whereas `q16` in `Run 5` was a correct rejection of an unsupported number (`"1.5"` when the document states `900` seconds) (detailed in [docs/failure_analysis.md](docs/failure_analysis.md)).
- **Local logging of rejected drafts**: Rejected answer drafts are written to `logs/agent.log`, which stays on your machine and is excluded from git; it can contain text from your documents, and there is no setting to turn file logging off, so delete `logs/agent.log` if that matters.

---

## License

Licensed under the [MIT License](LICENSE) (`Copyright (c) 2026 Aashi Vora`).
