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

| Metric | Baseline | Baseline (Current Scorer) | Run 2 (Retrieval + Prompt) | Run 3 (Deterministic Citations) | Run 4 (Grounding + Latency Safe Defaults) | Run 5 (Top-10 Rerank + Identifier Refusal) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Retrieval Hit Rate (Answerable)** | 18/20 (90.00%) | 18/20 (90.00%) | 20/20 (100.00%) | 20/20 (100.00%) | 20/20 (100.00%) | 20/20 (100.00%) |
| - Single-Fact Retrieval Hit Rate | 14/15 (93.33%) | 14/15 (93.33%) | 15/15 (100.00%) | 15/15 (100.00%) | 15/15 (100.00%) | 15/15 (100.00%) |
| - Multi-Page Retrieval Hit Rate | 4/5 (80.00%) | 4/5 (80.00%) | 5/5 (100.00%) | 5/5 (100.00%) | 5/5 (100.00%) | 5/5 (100.00%) |
| **Answer Keyword Match Rate (Answerable)** | 18/20 (90.00%) | 19/20 (95.00%) | 20/20 (100.00%) | 20/20 (100.00%) | 19/20 (95.00%) | 18/20 (90.00%) |
| - Single-Fact Keyword Match Rate | 14/15 (93.33%) | 15/15 (100.00%) | 15/15 (100.00%) | 15/15 (100.00%) | 14/15 (93.33%) | 14/15 (93.33%) |
| - Multi-Page Keyword Match Rate | 4/5 (80.00%) | 4/5 (80.00%) | 5/5 (100.00%) | 5/5 (100.00%) | 5/5 (100.00%) | 4/5 (80.00%) |
| **Citation Page Correctness (Answerable)** | 0/20 (0.00%) | 0/20 (0.00%) | 0/20 (0.00%) | 20/20 (100.00%) | 19/20 (95.00%) | 18/20 (90.00%) |
| - Single-Fact Citation Correctness | 0/15 (0.00%) | 0/15 (0.00%) | 0/15 (0.00%) | 15/15 (100.00%) | 14/15 (93.33%) | 14/15 (93.33%) |
| - Multi-Page Citation Correctness | 0/5 (0.00%) | 0/5 (0.00%) | 0/5 (0.00%) | 5/5 (100.00%) | 5/5 (100.00%) | 4/5 (80.00%) |
| **Refusal Correctness (Unanswerable)** | 5/5 (100.00%) | 5/5 (100.00%) | 4/5 (80.00%) | 4/5 (80.00%) | 5/5 (100.00%) | 5/5 (100.00%) |
| **Retrieval Latency p50** | 2114.47 ms | 2122.33 ms | 2110.75 ms | 2124.43 ms | 2079.33 ms | 2096.94 ms |
| **Retrieval Latency p95** | 2172.60 ms | 2196.15 ms | 2195.41 ms | 2206.09 ms | 2104.55 ms | 2125.79 ms |
| **End-to-End Latency p50** | 14.622 s | 12.817 s | 22.409 s | 21.470 s | 21.368 s | 24.645 s |
| **End-to-End Latency p95** | 20.644 s | 21.262 s | 28.848 s | 28.564 s | 26.173 s | 31.148 s |

Reports: [Baseline](docs/eval_results_baseline.md) (`eval/results_baseline.json`), [Baseline Current Scorer](docs/eval_results_baseline_current_scoring.md) (`eval/results_baseline_current_scoring.json`), [Run 2](docs/eval_results.md) (`eval/results.json`), [Run 3](docs/eval_results_run3.md) (`eval/results_run3.json`), [Run 4](docs/eval_results_run4.md) (`eval/results_run4.json`), [Run 5](docs/eval_results_run5.md) (`eval/results_run5.json`).

### Held-Out Set (12 Questions): Before vs. After Run 5 Changes

| Metric | Held-Out Before | Held-Out After |
| :--- | :--- | :--- |
| **Retrieval Hit Rate (Answerable)** | 7/7 (100.00%) | 7/7 (100.00%) |
| - Single-Fact Retrieval Hit Rate | 4/4 (100.00%) | 4/4 (100.00%) |
| - Multi-Page Retrieval Hit Rate | 3/3 (100.00%) | 3/3 (100.00%) |
| **Answer Keyword Match Rate (Answerable)** | 7/7 (100.00%) | 7/7 (100.00%) |
| - Single-Fact Keyword Match Rate | 4/4 (100.00%) | 4/4 (100.00%) |
| - Multi-Page Keyword Match Rate | 3/3 (100.00%) | 3/3 (100.00%) |
| **Citation Page Correctness (Answerable)** | 7/7 (100.00%) | 7/7 (100.00%) |
| - Single-Fact Citation Correctness | 4/4 (100.00%) | 4/4 (100.00%) |
| - Multi-Page Citation Correctness | 3/3 (100.00%) | 3/3 (100.00%) |
| **Refusal Correctness (Unanswerable)** | 5/5 (100.00%) | 5/5 (100.00%) |
| **Retrieval Latency p50** | 2098.31 ms | 2115.76 ms |
| **Retrieval Latency p95** | 2115.80 ms | 2193.47 ms |
| **End-to-End Latency p50** | 25.821 s | 17.483 s |
| **End-to-End Latency p95** | 33.691 s | 23.482 s |

Reports: [Held-Out Before](docs/eval_heldout_before.md) (`eval/results_heldout_before.json`), [Held-Out After](docs/eval_heldout_after.md) (`eval/results_heldout_after.json`).

### What I learned

Detailed per-question failure traces and root-cause categories are documented in [docs/failure_analysis.md](docs/failure_analysis.md).

- **What improved**: Raising `n_results` from `2` to `4` with `0.60` distance filtering and near-duplicate removal lifted Retrieval Hit Rate from `18/20 (90.00%)` to `20/20 (100.00%)`. Appending `Sources:` in code fixed Citation Correctness from `0/20 (0.00%)` to `20/20 (100.00%)` in Run 3 (`18/20` in Run 5, `7/7` on Held-Out). Deterministic grounding checks (`Run 4`) and missing-identifier retrieval refusal (`Run 5`) restored Refusal Correctness to `5/5 (100.00%)` while avoiding wasted LLM synthesis calls on missing identifiers (`q24`: `6.322 s`; Held-Out `h11`: `28.540 s` → `4.633 s`, `h12`: `27.673 s` → `2.723 s`; Held-Out `E2E p50`: `25.821 s` → `17.483 s`).
- **What got worse**: Expanding retrieval context (`n_results=4`) slowed CPU end-to-end latency on the 25-question set compared to Baseline (`14.622 s` `p50` / `20.644 s` `p95` vs. `21.368 s`–`24.645 s` `p50` / `26.173 s`–`31.148 s` `p95`), and Run 5 retrieval latency ticked up slightly vs. Held-Out Before (`2098.31 ms` → `2115.76 ms` `p50`, `2115.80 ms` → `2193.47 ms` `p95`). Additionally, strict numeric grounding checks caused false refusals when `llama3.2:3b` generated unprinted/converted numbers or hit the `"16:30."` period regex bug (`q04` in Run 4 & Run 5; `q16` in Run 5), lowering 25-question Keyword Match and Citation Correctness from `20/20 (100.00%)` (Run 3) to `19/20 (95.00%)` (Run 4) and `18/20 (90.00%)` (Run 5).
- **What the small 3B model cannot do reliably**: `llama3.2:3b` scored `0/20 (0.00%)` when asked to write page citations itself, emitted occasional malformed tool JSON (`q14`) or wrong/skipped tool calls (`q07`, `q18`) before prompt tightening, hallucinated across near-matching entities (`Pelagic-7` specs attributed to `Pelagic-8` on `q24` in Runs 2–3), and sometimes converted or misstated numbers that failed deterministic grounding (`q04`, `q16`).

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

- `docs/screenshots/chat.png` — *(Placeholder: 3-panel Next.js workspace showing PDF upload/list, local chat conversation, and `"Offline mode: no cloud calls"` badge.)*
- `docs/screenshots/citations.png` — *(Placeholder: Right-hand Citations & Tools panel showing retrieved file/page snippets, invoked tool name, and response latency in ms.)*
- `docs/demo.gif` — *(Placeholder: Short walkthrough of multi-PDF upload, document Q&A with deterministic `Sources:` citations, and tool-call execution.)*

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
- **Small 3B model & CPU-only latency**: `llama3.2:3b` relies on deterministic code guardrails for `Sources:` citations, grounding verification, and missing-identifier refusals, and runs at `24.645 s` (`p50`) / `31.148 s` (`p95`) end-to-end on the 25-question set (`17.483 s` `p50` / `23.482 s` `p95` on the 12-question held-out set) on CPU.
- **Strict grounding regex sensitivity**: `check_answer_grounding` stops hallucinated numbers/entities, but produced false refusals on `q04` (`Run 4` and `Run 5`, `"30"` vs. `"16:30."`) and `q16` (`Run 5`, `"1.5"` vs. `"900-second"`) when the 3B model paraphrased values or hit sentence-period boundaries (detailed in [docs/failure_analysis.md](docs/failure_analysis.md)).

---

## License

Licensed under the [MIT License](LICENSE) (`Copyright (c) 2026 Aashi Vora`).
