# Offline AI Agent

[![CI](https://github.com/Aashi0105/Ofline-Ai-Agent/actions/workflows/ci.yml/badge.svg)](https://github.com/Aashi0105/Ofline-Ai-Agent/actions/workflows/ci.yml)

1. A 100% local RAG and tool-calling AI agent built with Ollama (`llama3.2:3b`, `nomic-embed-text`), ChromaDB, FastAPI, Next.js, and Streamlit.
2. Runs completely offline on your machine so private PDFs, CSVs, and query logs never leave localhost or touch cloud APIs.
3. See measured accuracy, citation reliability, and CPU latency in [Results](#results).

---

## Results

Evaluated on **25 questions** (`15` single-fact, `5` multi-page, `5` unanswerable) across 4 short 3-page PDFs (`12` pages, `12` chunks) using `llama3.2:3b` (chat/tool calling) and `nomic-embed-text` (embeddings), running **CPU-only** via Ollama on `Intel(R) Core(TM) Ultra 5 226V` (`8` cores / `8` threads), `15.55 GB` RAM, `Windows 11`.

| Metric | Baseline | Run 2 (Retrieval + Prompt) | Run 3 (Deterministic Citations) |
| :--- | :--- | :--- | :--- |
| **Retrieval Hit Rate (Answerable)** | 18/20 (90.00%) | 20/20 (100.00%) | 20/20 (100.00%) |
| - Single-Fact Retrieval Hit Rate | 14/15 (93.33%) | 15/15 (100.00%) | 15/15 (100.00%) |
| - Multi-Page Retrieval Hit Rate | 4/5 (80.00%) | 5/5 (100.00%) | 5/5 (100.00%) |
| **Answer Keyword Match Rate (Answerable)** | 18/20 (90.00%) | 20/20 (100.00%) | 20/20 (100.00%) |
| - Single-Fact Keyword Match Rate | 14/15 (93.33%) | 15/15 (100.00%) | 15/15 (100.00%) |
| - Multi-Page Keyword Match Rate | 4/5 (80.00%) | 5/5 (100.00%) | 5/5 (100.00%) |
| **Citation Page Correctness (Answerable)** | 0/20 (0.00%) | 0/20 (0.00%) | 20/20 (100.00%) |
| - Single-Fact Citation Correctness | 0/15 (0.00%) | 0/15 (0.00%) | 15/15 (100.00%) |
| - Multi-Page Citation Correctness | 0/5 (0.00%) | 0/5 (0.00%) | 5/5 (100.00%) |
| **Refusal Correctness (Unanswerable)** | 5/5 (100.00%) | 4/5 (80.00%) | 4/5 (80.00%) |
| **Retrieval Latency p50** | 2114.47 ms | 2110.75 ms | 2124.43 ms |
| **Retrieval Latency p95** | 2172.60 ms | 2195.41 ms | 2206.09 ms |
| **End-to-End Latency p50** | 14.622 s | 22.409 s | 21.470 s |
| **End-to-End Latency p95** | 20.644 s | 28.848 s | 28.564 s |

*Note: Baseline and Run 2 scored prose `Page` mentions anywhere in the answer, while Run 3 scored the code-appended `Sources:` line; re-running the original `13a0108` baseline agent under the Run 3 scorer also scored `0/20 (0.00%)` on citations (see [docs/eval_results_baseline_current_scoring.md](docs/eval_results_baseline_current_scoring.md)). Detailed reports: [Baseline](docs/eval_results_baseline.md), [Run 2](docs/eval_results.md), [Run 3](docs/eval_results_run3.md).*

### What I learned

- **What improved**: Increasing `n_results` from `2` to `4` with a `0.60` squared-L2 distance threshold, near-duplicate removal, and stricter tool-use prompting raised Retrieval Hit Rate and Answer Keyword Match from `18/20 (90.00%)` to `20/20 (100.00%)`. Generating `Sources:` deterministically in code raised Citation Page Correctness from `0/20 (0.00%)` to `20/20 (100.00%)`.
- **What got worse**: Refusal Correctness dropped from `5/5 (100.00%)` (Baseline) to `4/5 (80.00%)` (Run 2 and Run 3). End-to-end latency increased from `14.622 s` (`p50`) / `20.644 s` (`p95`) to `22.409 s` / `28.848 s` in Run 2 and `21.470 s` / `28.564 s` in Run 3 due to larger context (`n_results=4`) and prompt tokens on CPU; retrieval `p95` also increased slightly (`2172.60 ms` → `2195.41 ms` → `2206.09 ms`).
- **What the small 3B model cannot do reliably**: `llama3.2:3b` failed to emit page citations on its own (`0/20` in Baseline and Run 2), occasionally skipped `search_documents` or emitted malformed tool JSON (`q14`, `q18` in Baseline), and confused near-match documents — on `q24` (asking about the `Pelagic-8` glider), it retrieved `Pelagic-7` chunks and attributed `Pelagic-7`'s `12.0 kHz` beacon / `64 kg` spec to `Pelagic-8` instead of refusing.

---

## Architecture

```mermaid
flowchart TD
    subgraph Clients ["Local User Interfaces"]
        NextUI["Next.js Frontend (localhost:3000)"]
        StreamlitUI["Streamlit UI (localhost:8501)"]
        CLI["CLI Runner (agent.py / ingest.py)"]
    end

    subgraph Backend ["FastAPI Backend (api/main.py on localhost:8000)"]
        DocAPI["/documents (GET, POST, DELETE)"]
        ChatAPI["/chat (POST)"]
        HealthAPI["/health (GET)"]
    end

    subgraph AgentCore ["Offline Agent & Shared Tools (tools.py)"]
        Ingest["ingest.py (pypdf + 1000-char chunking)"]
        Loop["agent.py / tools.py (Tool Loop + Sources)"]
        Tools["search_documents | safe_calculator | inspect_dataset"]
    end

    subgraph LocalRuntime ["100% Local Storage & Models"]
        Chroma[("ChromaDB (./chroma_db)")]
        Ollama["Ollama (localhost:11434)\nllama3.2:3b + nomic-embed-text"]
    end

    NextUI -->|REST + CORS| Backend
    DocAPI --> Ingest
    ChatAPI --> Loop
    HealthAPI --> Ollama
    HealthAPI --> Chroma
    StreamlitUI --> Loop
    StreamlitUI --> Ingest
    CLI --> Loop
    Ingest --> Chroma
    Loop --> Tools
    Tools --> Chroma
    Loop --> Ollama
    Chroma -->|Local Embeddings| Ollama
```

---

## Features & Tech Stack

- **100% Offline**: Local inference (`llama3.2:3b`) and embeddings (`nomic-embed-text`) via Ollama at `localhost:11434`; ChromaDB telemetry explicitly disabled (`anonymized_telemetry=False`).
- **Deterministic Citations & Refusal**: Appends `Sources: <file> (Page <page>), ...` in code from distance-filtered, deduplicated ChromaDB chunks, and returns `"I could not find this in the uploaded documents."` when nothing passes the threshold.
- **Sandboxed AST Math Evaluator**: `ast.parse(..., mode='eval')` whitelist (`+`, `-`, `*`, `/`, `**`, unary `-`) rejecting non-numeric constants, calls, attributes, unknown names, and huge exponents (`MAX_EXPONENT = 1000`).
- **CSV Profiler**: Summarizes CSV schema, head rows, and descriptive statistics via `pandas`.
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

---

## Tests

Install test dependencies and run the offline pytest suite (no running Ollama server required; `@pytest.mark.integration` tests are skipped by default):

```bash
pip install -r requirements-dev.txt
pytest -v
```

Latest run (`.\venv\Scripts\python.exe -m pytest -v`): **68 collected — 67 passed, 1 skipped, 0 failed** in `11.81s`.

To include live Ollama integration tests (`llama3.2:3b` and `nomic-embed-text` running locally):
```bash
pytest --run-integration
```

---

## Project Structure

```text
Ofline-Ai-Agent/
├── agent.py              # CLI agent loop reusing shared tools
├── app.py                # Streamlit UI reusing shared tools
├── ingest.py             # PDF chunking (1000 chars, 200 overlap) and ChromaDB ingestion
├── tools.py              # Shared retrieval, distance filtering, deduplication, AST math, CSV & Sources helpers
├── api/                  # FastAPI backend (/health, /documents, /chat)
├── frontend/             # Next.js App Router + TypeScript + Tailwind UI
├── eval/                 # 4 evaluation PDFs, 25 questions, run_eval.py, and JSON result logs
├── docs/                 # Baseline, Run 2, Run 3 eval reports & docs/screenshots/
├── tests/                # Pytest unit suite + opt-in Ollama integration test
├── requirements.txt      # Runtime dependencies
├── requirements-dev.txt  # Dev/test dependencies (includes pytest)
└── .github/workflows/ci.yml
```

---

## Limitations

- **Single-document upload in Streamlit UI**: Uploading a new PDF in `app.py` clears the existing ChromaDB collection before indexing; use the FastAPI backend (`api/`) to index and manage multiple PDFs concurrently.
- **Fixed CSV path in Streamlit UI**: `app.py` saves uploaded CSVs to `data/data.csv` and directs CSV queries there (`agent.py` and `api/` accept arbitrary `csv_path`).
- **Small evaluation set**: The benchmark uses 25 questions across 4 short PDFs (12 pages total), so single-question differences (`4–5 pp`, or `20 pp` on 5-question subsets) are not statistically conclusive.
- **Small 3B model & CPU-only latency**: `llama3.2:3b` cannot reliably self-cite pages or distinguish closely named entities (`Pelagic-7` vs. `Pelagic-8`) without code guardrails, and runs at `21.470 s` (`p50`) / `28.564 s` (`p95`) end-to-end on CPU.

---

## License

This project is currently not yet licensed.
