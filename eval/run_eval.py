import argparse
import datetime
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

import chromadb
from chromadb.utils.embedding_functions import OllamaEmbeddingFunction
import numpy as np
import ollama
from pypdf import PdfReader

REPO_ROOT = Path(__file__).resolve().parent.parent
EVAL_DIR = Path(__file__).resolve().parent
DOCS_DIR = EVAL_DIR / "docs"
QUESTIONS_PATH = EVAL_DIR / "questions.json"
EVAL_DB_DIR = EVAL_DIR / ".chroma_db"
RESULTS_JSON_PATH = EVAL_DIR / "results.json"
REPORT_MD_PATH = REPO_ROOT / "docs" / "eval_results.md"

EMBED_MODEL = "nomic-embed-text"
CHAT_MODEL = "llama3.2:3b"
OLLAMA_EMBED_URL = "http://localhost:11434/api/embeddings"
MAX_CHAT_TURNS = 10

REFUSAL_PATTERNS = [
    r"\bnot\s+(?:mentioned|stated|provided|found|specified|included|covered|present|available|given|contained)\b",
    r"\bnot\s+in\s+the\s+(?:provided\s+)?(?:document|documents|text|database|files?|sources?|context)\b",
    r"\b(?:does|do|did)\s+not\s+(?:mention|contain|include|provide|state|specify|have)\b",
    r"\b(?:doesn't|don't|didn't)\s+(?:mention|contain|include|provide|state|specify|have)\b",
    r"\bno\s+(?:information|mention|details?|data|record|results?)\b",
    r"\b(?:cannot|can't|could\s+not|couldn't|unable\s+to)\s+(?:find|determine|answer|locate|verify)\b",
    r"\binsufficient\s+information\b",
    r"\bno\s+relevant\s+documents?\s+found\b",
]


def check_ollama_ready() -> list[str]:
    """Verify Ollama server is reachable and required models are installed."""
    try:
        listing = ollama.list()
    except Exception as exc:
        raise RuntimeError(
            f"Ollama server is not reachable: {exc}. "
            "Ensure Ollama is running (http://localhost:11434) before running evaluation."
        ) from exc

    models: list[str] = []
    raw_models = getattr(listing, "models", None)
    if raw_models is None and isinstance(listing, dict):
        raw_models = listing.get("models", [])
    for m in raw_models or []:
        name = getattr(m, "model", None) or (m.get("name") if isinstance(m, dict) else None) or getattr(m, "name", None)
        if name:
            models.append(name)

    has_chat = any(m == CHAT_MODEL or m.startswith(f"{CHAT_MODEL}:") for m in models)
    has_embed = any(m == EMBED_MODEL or m.startswith(f"{EMBED_MODEL}:") for m in models)
    if not has_chat or not has_embed:
        raise RuntimeError(
            f"Missing required Ollama models. Found: {models}. "
            f"Required: '{CHAT_MODEL}' and '{EMBED_MODEL}'."
        )
    return models


def get_hardware_info() -> dict[str, str]:
    """Collect local OS, CPU, RAM, and GPU details without guessing."""
    info: dict[str, str] = {
        "os": f"{platform.system()} {platform.release()} ({platform.machine()})",
        "python": platform.python_version(),
        "cpu": platform.processor() or "Unknown",
        "ram_gb": "Unknown",
        "gpu": "Unknown",
    }
    if platform.system() == "Windows":
        try:
            ps_cmd = (
                "$cpu = Get-CimInstance Win32_Processor | Select-Object -First 1 Name,NumberOfCores,NumberOfLogicalProcessors; "
                "$cs = Get-CimInstance Win32_ComputerSystem | Select-Object -First 1 TotalPhysicalMemory; "
                "$gpu = Get-CimInstance Win32_VideoController | Select-Object -ExpandProperty Name; "
                "@{cpu=$cpu.Name; cores=$cpu.NumberOfCores; threads=$cpu.NumberOfLogicalProcessors; "
                "ram=$cs.TotalPhysicalMemory; gpu=($gpu -join '; ')} | ConvertTo-Json -Compress"
            )
            out = subprocess.check_output(
                ["powershell", "-NoProfile", "-Command", ps_cmd],
                text=True,
                timeout=15,
            ).strip()
            data = json.loads(out)
            if data.get("cpu"):
                info["cpu"] = f"{data['cpu']} ({data.get('cores')} cores / {data.get('threads')} threads)"
            if data.get("ram"):
                ram_gb = float(data["ram"]) / (1024 ** 3)
                info["ram_gb"] = f"{ram_gb:.2f} GB"
            if data.get("gpu"):
                info["gpu"] = str(data["gpu"])
        except Exception:
            pass
    return info


def ingest_eval_docs() -> tuple[Any, dict[str, Any]]:
    """Ingest all PDFs in eval/docs/ into a fresh isolated ChromaDB collection."""
    db_dir = Path(tempfile.mkdtemp(prefix="offlineagent_eval_chroma_"))

    ollama_ef = OllamaEmbeddingFunction(url=OLLAMA_EMBED_URL, model_name=EMBED_MODEL)
    client = chromadb.PersistentClient(path=str(db_dir))
    collection = client.get_or_create_collection(name="documents", embedding_function=ollama_ef)

    pdf_files = sorted(DOCS_DIR.glob("*.pdf"))
    if not pdf_files:
        raise RuntimeError(f"No PDF files found in {DOCS_DIR}")

    total_pages = 0
    total_chunks = 0
    t0 = time.perf_counter()

    for pdf_path in pdf_files:
        reader = PdfReader(str(pdf_path))
        all_chunks: list[str] = []
        all_metadatas: list[dict[str, Any]] = []
        all_ids: list[str] = []

        for i, page in enumerate(reader.pages):
            total_pages += 1
            text = page.extract_text()
            if text:
                chunks = [text[j : j + 1000] for j in range(0, len(text), 800)]
                for k, chunk in enumerate(chunks):
                    all_chunks.append(chunk)
                    all_metadatas.append({"source": pdf_path.name, "page": i + 1})
                    all_ids.append(f"{pdf_path.name}_p{i}_c{k}")

        if all_chunks:
            collection.add(documents=all_chunks, metadatas=all_metadatas, ids=all_ids)
            total_chunks += len(all_chunks)

    ingest_seconds = time.perf_counter() - t0
    stats = {
        "num_pdfs": len(pdf_files),
        "pdf_files": [p.name for p in pdf_files],
        "total_pages": total_pages,
        "total_chunks": total_chunks,
        "ingest_seconds": ingest_seconds,
    }
    return collection, stats


def normalize_for_kw(text: str) -> str:
    return re.sub(r"(?<=\d),(?=\d)", "", text.lower())


def check_keywords(answer: str, expected_keywords: list[str]) -> tuple[bool, list[str]]:
    ans_norm = normalize_for_kw(answer)
    ans_raw = answer.lower()
    missing: list[str] = []
    for kw in expected_keywords:
        kw_raw = kw.lower()
        kw_norm = normalize_for_kw(kw)
        if kw_raw not in ans_raw and kw_norm not in ans_norm:
            missing.append(kw)
    return len(missing) == 0, missing


def extract_sources_line_citations(answer: str) -> list[tuple[str, int]]:
    """Parse (file, page) pairs from the code-generated 'Sources:' line."""
    match = re.search(r"^Sources:\s*(.+)$", answer, flags=re.MULTILINE)
    if not match:
        return []
    pairs: list[tuple[str, int]] = []
    for item_match in re.finditer(r"([^,\n]+?)\s*\(\s*[Pp]age\s+(\d+)\s*\)", match.group(1)):
        file_name = item_match.group(1).strip()
        page_num = int(item_match.group(2))
        pairs.append((file_name, page_num))
    return pairs


def extract_cited_pages(answer: str) -> list[int]:
    return sorted({page for _, page in extract_sources_line_citations(answer)})


def check_refusal(answer: str) -> bool:
    if not answer.strip():
        return False
    low = answer.lower()
    return any(re.search(pat, low) for pat in REFUSAL_PATTERNS)


def percentile(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    return float(np.percentile(values, p))


def run_evaluation(
    results_json_path: Path = RESULTS_JSON_PATH,
    report_md_path: Path = REPORT_MD_PATH,
) -> dict[str, Any]:
    os.chdir(REPO_ROOT)
    models = check_ollama_ready()
    hardware = get_hardware_info()

    with open(QUESTIONS_PATH, "r", encoding="utf-8") as f:
        questions = json.load(f)

    print(f"Ollama ready with models: {models}")
    print("Ingesting evaluation PDFs...")
    eval_collection, ingest_stats = ingest_eval_docs()
    print(
        f"Ingested {ingest_stats['num_pdfs']} PDFs, "
        f"{ingest_stats['total_pages']} pages, "
        f"{ingest_stats['total_chunks']} chunks in {ingest_stats['ingest_seconds']:.2f}s"
    )

    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))
    import agent  # noqa: E402
    import tools  # noqa: E402

    # Swap agent's collection to the isolated eval collection without modifying agent.py
    agent.collection = eval_collection
    orig_chat = agent.ollama.chat

    per_question_results: list[dict[str, Any]] = []
    all_retrieval_latencies_ms: list[float] = []
    all_e2e_latencies_s: list[float] = []

    for idx, q in enumerate(questions, start=1):
        print(f"\n[{idx}/{len(questions)}] ({q['category']}) {q['id']}: {q['question']}")

        q_retrieval_calls: list[dict[str, Any]] = []
        q_tool_calls: list[dict[str, Any]] = []
        q_answers: list[str] = []
        chat_turns = 0
        error_msg: str | None = None

        def instrumented_search(query: str) -> str:
            t_ret_start = time.perf_counter()
            items = tools.retrieve_documents(agent.collection, query)
            ret_ms = (time.perf_counter() - t_ret_start) * 1000.0
            all_retrieval_latencies_ms.append(ret_ms)

            retrieved_items = [
                {
                    "source": item["file"],
                    "page": item["page"],
                    "text": item["snippet"],
                    "distance": item["distance"],
                }
                for item in items
            ]
            q_retrieval_calls.append(
                {
                    "query": query,
                    "latency_ms": ret_ms,
                    "retrieved": retrieved_items,
                }
            )

            return tools.format_retrieval_results(items)

        def instrumented_chat(*args: Any, **kwargs: Any) -> Any:
            nonlocal chat_turns
            chat_turns += 1
            if chat_turns > MAX_CHAT_TURNS:
                raise RuntimeError(f"Exceeded max chat turns ({MAX_CHAT_TURNS})")
            resp = orig_chat(*args, **kwargs)
            msg = resp.get("message", {}) if isinstance(resp, dict) else resp["message"]
            if msg.get("tool_calls"):
                for tc in msg["tool_calls"]:
                    fn = tc.get("function", {})
                    q_tool_calls.append(
                        {"name": fn.get("name"), "arguments": fn.get("arguments")}
                    )
            elif msg.get("content"):
                q_answers.append(msg["content"])
            return resp

        agent.search_documents = instrumented_search
        agent.ollama.chat = instrumented_chat

        t_q_start = time.perf_counter()
        returned_answer = ""
        try:
            returned_answer = agent.run_agent(q["question"]) or ""
        except Exception as exc:
            error_msg = f"{type(exc).__name__}: {exc}"
            print(f"ERROR on {q['id']}: {error_msg}")
        finally:
            agent.ollama.chat = orig_chat

        e2e_s = time.perf_counter() - t_q_start
        all_e2e_latencies_s.append(e2e_s)

        final_answer = returned_answer if returned_answer else (q_answers[-1] if q_answers else "")
        retrieved_pairs = {
            (item["source"], item["page"])
            for call in q_retrieval_calls
            for item in call["retrieved"]
            if item["page"] is not None
        }

        expected_source = q.get("expected_source")
        expected_pages = q.get("expected_pages", [])
        expected_keywords = q.get("expected_keywords", [])
        cited_source_pairs = extract_sources_line_citations(final_answer)
        cited_pages = sorted({p for _, p in cited_source_pairs})

        if q["category"] != "unanswerable":
            expected_pairs = {(expected_source, p) for p in expected_pages}
            retrieval_hit = expected_pairs.issubset(retrieved_pairs) and len(expected_pairs) > 0
            kw_match, missing_kws = check_keywords(final_answer, expected_keywords)
            citation_correct = (
                bool(expected_pages)
                and expected_pairs.issubset(set(cited_source_pairs))
                and set(cited_source_pairs).issubset(retrieved_pairs)
            )
            refusal_correct = None
        else:
            retrieval_hit = None
            kw_match = None
            missing_kws = []
            citation_correct = None
            refusal_correct = (error_msg is None) and check_refusal(final_answer)

        pre_grounding_answer = (
            q_answers[-1]
            if (
                q_answers
                and final_answer == tools.REFUSAL_ANSWER
                and q_answers[-1].strip() != tools.REFUSAL_ANSWER
            )
            else None
        )

        per_question_results.append(
            {
                "id": q["id"],
                "category": q["category"],
                "question": q["question"],
                "expected_source": expected_source,
                "expected_pages": expected_pages,
                "expected_keywords": expected_keywords,
                "final_answer": final_answer,
                "pre_grounding_answer": pre_grounding_answer,
                "tool_calls": q_tool_calls,
                "retrieval_calls": q_retrieval_calls,
                "retrieved_pairs": [
                    {"source": s, "page": p} for (s, p) in sorted(retrieved_pairs)
                ],
                "cited_sources": [
                    {"file": f, "page": p} for (f, p) in cited_source_pairs
                ],
                "cited_pages": cited_pages,
                "retrieval_hit": retrieval_hit,
                "keyword_match": kw_match,
                "missing_keywords": missing_kws,
                "citation_correct": citation_correct,
                "refusal_correct": refusal_correct,
                "e2e_latency_s": e2e_s,
                "error": error_msg,
            }
        )

    answerable = [r for r in per_question_results if r["category"] != "unanswerable"]
    single_fact = [r for r in per_question_results if r["category"] == "single_fact"]
    multi_page = [r for r in per_question_results if r["category"] == "multi_page"]
    unanswerable = [r for r in per_question_results if r["category"] == "unanswerable"]

    def rate(items: list[dict[str, Any]], key: str) -> tuple[int, int, float]:
        total = len(items)
        passed = sum(1 for x in items if x.get(key) is True)
        pct = (passed / total * 100.0) if total else 0.0
        return passed, total, pct

    ret_p, ret_t, ret_pct = rate(answerable, "retrieval_hit")
    sf_ret_p, sf_ret_t, sf_ret_pct = rate(single_fact, "retrieval_hit")
    mp_ret_p, mp_ret_t, mp_ret_pct = rate(multi_page, "retrieval_hit")

    kw_p, kw_t, kw_pct = rate(answerable, "keyword_match")
    sf_kw_p, sf_kw_t, sf_kw_pct = rate(single_fact, "keyword_match")
    mp_kw_p, mp_kw_t, mp_kw_pct = rate(multi_page, "keyword_match")

    cit_p, cit_t, cit_pct = rate(answerable, "citation_correct")
    sf_cit_p, sf_cit_t, sf_cit_pct = rate(single_fact, "citation_correct")
    mp_cit_p, mp_cit_t, mp_cit_pct = rate(multi_page, "citation_correct")

    ref_p, ref_t, ref_pct = rate(unanswerable, "refusal_correct")

    summary = {
        "timestamp": datetime.datetime.now().astimezone().isoformat(),
        "models": {"chat": CHAT_MODEL, "embed": EMBED_MODEL},
        "hardware": hardware,
        "retrieval_config": {
            "n_results": tools.DEFAULT_N_RESULTS,
            "max_distance": tools.DEFAULT_MAX_DISTANCE,
            "near_duplicate_threshold": tools.NEAR_DUPLICATE_THRESHOLD,
        },
        "ingestion": ingest_stats,
        "counts": {
            "total": len(per_question_results),
            "single_fact": len(single_fact),
            "multi_page": len(multi_page),
            "unanswerable": len(unanswerable),
            "retrieval_calls_total": len(all_retrieval_latencies_ms),
        },
        "metrics": {
            "retrieval_hit_rate": {"passed": ret_p, "total": ret_t, "pct": ret_pct},
            "retrieval_hit_rate_single_fact": {"passed": sf_ret_p, "total": sf_ret_t, "pct": sf_ret_pct},
            "retrieval_hit_rate_multi_page": {"passed": mp_ret_p, "total": mp_ret_t, "pct": mp_ret_pct},
            "keyword_match_rate": {"passed": kw_p, "total": kw_t, "pct": kw_pct},
            "keyword_match_rate_single_fact": {"passed": sf_kw_p, "total": sf_kw_t, "pct": sf_kw_pct},
            "keyword_match_rate_multi_page": {"passed": mp_kw_p, "total": mp_kw_t, "pct": mp_kw_pct},
            "citation_correctness": {"passed": cit_p, "total": cit_t, "pct": cit_pct},
            "citation_correctness_single_fact": {"passed": sf_cit_p, "total": sf_cit_t, "pct": sf_cit_pct},
            "citation_correctness_multi_page": {"passed": mp_cit_p, "total": mp_cit_t, "pct": mp_cit_pct},
            "refusal_correctness": {"passed": ref_p, "total": ref_t, "pct": ref_pct},
            "retrieval_latency_ms": {
                "p50": percentile(all_retrieval_latencies_ms, 50),
                "p95": percentile(all_retrieval_latencies_ms, 95),
                "min": min(all_retrieval_latencies_ms) if all_retrieval_latencies_ms else 0.0,
                "max": max(all_retrieval_latencies_ms) if all_retrieval_latencies_ms else 0.0,
            },
            "e2e_latency_s": {
                "p50": percentile(all_e2e_latencies_s, 50),
                "p95": percentile(all_e2e_latencies_s, 95),
                "min": min(all_e2e_latencies_s) if all_e2e_latencies_s else 0.0,
                "max": max(all_e2e_latencies_s) if all_e2e_latencies_s else 0.0,
            },
        },
        "results": per_question_results,
    }

    with open(results_json_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    write_markdown_report(summary, report_md_path=report_md_path)
    return summary


def write_markdown_report(
    summary: dict[str, Any],
    report_md_path: Path = REPORT_MD_PATH,
) -> None:
    report_md_path.parent.mkdir(parents=True, exist_ok=True)
    m = summary["metrics"]
    hw = summary["hardware"]
    ing = summary["ingestion"]
    cnt = summary["counts"]

    lines: list[str] = [
        "# Evaluation Results",
        "",
        f"- **Date**: {summary['timestamp']}",
        f"- **Chat Model**: `{summary['models']['chat']}`",
        f"- **Embedding Model**: `{summary['models']['embed']}`",
        f"- **OS**: {hw['os']}",
        f"- **CPU**: {hw['cpu']}",
        f"- **RAM**: {hw['ram_gb']}",
        f"- **GPU**: {hw['gpu']}",
        f"- **Python**: {hw['python']}",
        f"- **Retrieval Settings**: `n_results={summary.get('retrieval_config', {}).get('n_results', 4)}`, `max_distance={summary.get('retrieval_config', {}).get('max_distance', 0.60)}` (squared L2), deduplication enabled",
        "",
        "## Corpus & Ingestion",
        "",
        f"- **PDFs ingested**: {ing['num_pdfs']} ({', '.join(ing['pdf_files'])})",
        f"- **Total pages**: {ing['total_pages']}",
        f"- **Total chunks**: {ing['total_chunks']} (1000-char window, 200-char overlap)",
        f"- **Ingestion time**: {ing['ingest_seconds']:.3f} s",
        "",
        "## Summary Metrics",
        "",
        f"Evaluated **{cnt['total']}** questions ({cnt['single_fact']} single-fact, {cnt['multi_page']} multi-page, {cnt['unanswerable']} unanswerable) through `agent.run_agent`.",
        "",
        "| Metric | Score | Percentage |",
        "| :--- | :--- | :--- |",
        f"| Retrieval Hit Rate (Answerable) | {m['retrieval_hit_rate']['passed']}/{m['retrieval_hit_rate']['total']} | {m['retrieval_hit_rate']['pct']:.2f}% |",
        f"| - Single-Fact Retrieval Hit Rate | {m['retrieval_hit_rate_single_fact']['passed']}/{m['retrieval_hit_rate_single_fact']['total']} | {m['retrieval_hit_rate_single_fact']['pct']:.2f}% |",
        f"| - Multi-Page Retrieval Hit Rate | {m['retrieval_hit_rate_multi_page']['passed']}/{m['retrieval_hit_rate_multi_page']['total']} | {m['retrieval_hit_rate_multi_page']['pct']:.2f}% |",
        f"| Answer Keyword Match Rate (Answerable) | {m['keyword_match_rate']['passed']}/{m['keyword_match_rate']['total']} | {m['keyword_match_rate']['pct']:.2f}% |",
        f"| - Single-Fact Keyword Match Rate | {m['keyword_match_rate_single_fact']['passed']}/{m['keyword_match_rate_single_fact']['total']} | {m['keyword_match_rate_single_fact']['pct']:.2f}% |",
        f"| - Multi-Page Keyword Match Rate | {m['keyword_match_rate_multi_page']['passed']}/{m['keyword_match_rate_multi_page']['total']} | {m['keyword_match_rate_multi_page']['pct']:.2f}% |",
        f"| Citation Page Correctness (Answerable) | {m['citation_correctness']['passed']}/{m['citation_correctness']['total']} | {m['citation_correctness']['pct']:.2f}% |",
        f"| - Single-Fact Citation Correctness | {m['citation_correctness_single_fact']['passed']}/{m['citation_correctness_single_fact']['total']} | {m['citation_correctness_single_fact']['pct']:.2f}% |",
        f"| - Multi-Page Citation Correctness | {m['citation_correctness_multi_page']['passed']}/{m['citation_correctness_multi_page']['total']} | {m['citation_correctness_multi_page']['pct']:.2f}% |",
        f"| Refusal Correctness (Unanswerable) | {m['refusal_correctness']['passed']}/{m['refusal_correctness']['total']} | {m['refusal_correctness']['pct']:.2f}% |",
        "",
        "## Latency",
        "",
        "| Stage | p50 | p95 | Min | Max | Sample Size |",
        "| :--- | :--- | :--- | :--- | :--- | :--- |",
        (
            f"| Retrieval (`search_documents` / Chroma + embed) | "
            f"{m['retrieval_latency_ms']['p50']:.2f} ms | "
            f"{m['retrieval_latency_ms']['p95']:.2f} ms | "
            f"{m['retrieval_latency_ms']['min']:.2f} ms | "
            f"{m['retrieval_latency_ms']['max']:.2f} ms | "
            f"{cnt['retrieval_calls_total']} calls |"
        ),
        (
            f"| End-to-End (`agent.run_agent`) | "
            f"{m['e2e_latency_s']['p50']:.3f} s | "
            f"{m['e2e_latency_s']['p95']:.3f} s | "
            f"{m['e2e_latency_s']['min']:.3f} s | "
            f"{m['e2e_latency_s']['max']:.3f} s | "
            f"{cnt['total']} questions |"
        ),
        "",
    ]

    baseline_path = EVAL_DIR / "results_baseline.json"
    run2_path = EVAL_DIR / "results.json"
    if baseline_path.exists():
        with open(baseline_path, "r", encoding="utf-8") as bf:
            base = json.load(bf)
        bm = base["metrics"]

        run2_metrics = None
        if run2_path.exists() and report_md_path.name != "eval_results.md":
            with open(run2_path, "r", encoding="utf-8") as r2f:
                run2_metrics = json.load(r2f)["metrics"]

        def _fmt_rate(entry: dict[str, Any]) -> str:
            return f"{entry['passed']}/{entry['total']} ({entry['pct']:.2f}%)"

        def _fmt_delta_pct(b_entry: dict[str, Any], a_entry: dict[str, Any]) -> str:
            diff = a_entry["pct"] - b_entry["pct"]
            sign = "+" if diff > 0 else ""
            return f"{sign}{diff:.2f} pp"

        def _fmt_delta_num(b_val: float, a_val: float, unit: str, decimals: int) -> str:
            diff = a_val - b_val
            sign = "+" if diff > 0 else ""
            return f"{sign}{diff:.{decimals}f} {unit}"

        if run2_metrics is not None:
            r2m = run2_metrics
            lines.extend(
                [
                    "## Comparison: Baseline vs. Run 2 vs. Run 3",
                    "",
                    "> **Note:** The evaluation set has only 25 questions (15 single-fact, 5 multi-page, 5 unanswerable), so small differences are not statistically conclusive.",
                    "",
                    "| Metric | Baseline | Run 2 | Run 3 |",
                    "| :--- | :--- | :--- | :--- |",
                    f"| Retrieval Hit Rate (Answerable) | {_fmt_rate(bm['retrieval_hit_rate'])} | {_fmt_rate(r2m['retrieval_hit_rate'])} | {_fmt_rate(m['retrieval_hit_rate'])} |",
                    f"| - Single-Fact Retrieval Hit Rate | {_fmt_rate(bm['retrieval_hit_rate_single_fact'])} | {_fmt_rate(r2m['retrieval_hit_rate_single_fact'])} | {_fmt_rate(m['retrieval_hit_rate_single_fact'])} |",
                    f"| - Multi-Page Retrieval Hit Rate | {_fmt_rate(bm['retrieval_hit_rate_multi_page'])} | {_fmt_rate(r2m['retrieval_hit_rate_multi_page'])} | {_fmt_rate(m['retrieval_hit_rate_multi_page'])} |",
                    f"| Answer Keyword Match Rate (Answerable) | {_fmt_rate(bm['keyword_match_rate'])} | {_fmt_rate(r2m['keyword_match_rate'])} | {_fmt_rate(m['keyword_match_rate'])} |",
                    f"| - Single-Fact Keyword Match Rate | {_fmt_rate(bm['keyword_match_rate_single_fact'])} | {_fmt_rate(r2m['keyword_match_rate_single_fact'])} | {_fmt_rate(m['keyword_match_rate_single_fact'])} |",
                    f"| - Multi-Page Keyword Match Rate | {_fmt_rate(bm['keyword_match_rate_multi_page'])} | {_fmt_rate(r2m['keyword_match_rate_multi_page'])} | {_fmt_rate(m['keyword_match_rate_multi_page'])} |",
                    f"| Citation Page Correctness (Answerable) | {_fmt_rate(bm['citation_correctness'])} | {_fmt_rate(r2m['citation_correctness'])} | {_fmt_rate(m['citation_correctness'])} |",
                    f"| - Single-Fact Citation Correctness | {_fmt_rate(bm['citation_correctness_single_fact'])} | {_fmt_rate(r2m['citation_correctness_single_fact'])} | {_fmt_rate(m['citation_correctness_single_fact'])} |",
                    f"| - Multi-Page Citation Correctness | {_fmt_rate(bm['citation_correctness_multi_page'])} | {_fmt_rate(r2m['citation_correctness_multi_page'])} | {_fmt_rate(m['citation_correctness_multi_page'])} |",
                    f"| Refusal Correctness (Unanswerable) | {_fmt_rate(bm['refusal_correctness'])} | {_fmt_rate(r2m['refusal_correctness'])} | {_fmt_rate(m['refusal_correctness'])} |",
                    f"| Retrieval Latency p50 | {bm['retrieval_latency_ms']['p50']:.2f} ms | {r2m['retrieval_latency_ms']['p50']:.2f} ms | {m['retrieval_latency_ms']['p50']:.2f} ms |",
                    f"| Retrieval Latency p95 | {bm['retrieval_latency_ms']['p95']:.2f} ms | {r2m['retrieval_latency_ms']['p95']:.2f} ms | {m['retrieval_latency_ms']['p95']:.2f} ms |",
                    f"| End-to-End Latency p50 | {bm['e2e_latency_s']['p50']:.3f} s | {r2m['e2e_latency_s']['p50']:.3f} s | {m['e2e_latency_s']['p50']:.3f} s |",
                    f"| End-to-End Latency p95 | {bm['e2e_latency_s']['p95']:.3f} s | {r2m['e2e_latency_s']['p95']:.3f} s | {m['e2e_latency_s']['p95']:.3f} s |",
                    "",
                ]
            )
        else:
            lines.extend(
                [
                    "## Before vs. After Comparison (vs. Baseline)",
                    "",
                    f"Baseline: `{base.get('timestamp', 'unknown')}` (`n_results=2`, no distance threshold, no deduplication, page-only citations).",
                    "",
                    "> **Note:** The evaluation set has only 25 questions (15 single-fact, 5 multi-page, 5 unanswerable), so small differences are not statistically conclusive.",
                    "",
                    "| Metric | Baseline | After | Change |",
                    "| :--- | :--- | :--- | :--- |",
                    f"| Retrieval Hit Rate (Answerable) | {_fmt_rate(bm['retrieval_hit_rate'])} | {_fmt_rate(m['retrieval_hit_rate'])} | {_fmt_delta_pct(bm['retrieval_hit_rate'], m['retrieval_hit_rate'])} |",
                    f"| - Single-Fact Retrieval Hit Rate | {_fmt_rate(bm['retrieval_hit_rate_single_fact'])} | {_fmt_rate(m['retrieval_hit_rate_single_fact'])} | {_fmt_delta_pct(bm['retrieval_hit_rate_single_fact'], m['retrieval_hit_rate_single_fact'])} |",
                    f"| - Multi-Page Retrieval Hit Rate | {_fmt_rate(bm['retrieval_hit_rate_multi_page'])} | {_fmt_rate(m['retrieval_hit_rate_multi_page'])} | {_fmt_delta_pct(bm['retrieval_hit_rate_multi_page'], m['retrieval_hit_rate_multi_page'])} |",
                    f"| Answer Keyword Match Rate (Answerable) | {_fmt_rate(bm['keyword_match_rate'])} | {_fmt_rate(m['keyword_match_rate'])} | {_fmt_delta_pct(bm['keyword_match_rate'], m['keyword_match_rate'])} |",
                    f"| - Single-Fact Keyword Match Rate | {_fmt_rate(bm['keyword_match_rate_single_fact'])} | {_fmt_rate(m['keyword_match_rate_single_fact'])} | {_fmt_delta_pct(bm['keyword_match_rate_single_fact'], m['keyword_match_rate_single_fact'])} |",
                    f"| - Multi-Page Keyword Match Rate | {_fmt_rate(bm['keyword_match_rate_multi_page'])} | {_fmt_rate(m['keyword_match_rate_multi_page'])} | {_fmt_delta_pct(bm['keyword_match_rate_multi_page'], m['keyword_match_rate_multi_page'])} |",
                    f"| Citation Page Correctness (Answerable) | {_fmt_rate(bm['citation_correctness'])} | {_fmt_rate(m['citation_correctness'])} | {_fmt_delta_pct(bm['citation_correctness'], m['citation_correctness'])} |",
                    f"| - Single-Fact Citation Correctness | {_fmt_rate(bm['citation_correctness_single_fact'])} | {_fmt_rate(m['citation_correctness_single_fact'])} | {_fmt_delta_pct(bm['citation_correctness_single_fact'], m['citation_correctness_single_fact'])} |",
                    f"| - Multi-Page Citation Correctness | {_fmt_rate(bm['citation_correctness_multi_page'])} | {_fmt_rate(m['citation_correctness_multi_page'])} | {_fmt_delta_pct(bm['citation_correctness_multi_page'], m['citation_correctness_multi_page'])} |",
                    f"| Refusal Correctness (Unanswerable) | {_fmt_rate(bm['refusal_correctness'])} | {_fmt_rate(m['refusal_correctness'])} | {_fmt_delta_pct(bm['refusal_correctness'], m['refusal_correctness'])} |",
                    f"| Retrieval Latency p50 | {bm['retrieval_latency_ms']['p50']:.2f} ms | {m['retrieval_latency_ms']['p50']:.2f} ms | {_fmt_delta_num(bm['retrieval_latency_ms']['p50'], m['retrieval_latency_ms']['p50'], 'ms', 2)} |",
                    f"| Retrieval Latency p95 | {bm['retrieval_latency_ms']['p95']:.2f} ms | {m['retrieval_latency_ms']['p95']:.2f} ms | {_fmt_delta_num(bm['retrieval_latency_ms']['p95'], m['retrieval_latency_ms']['p95'], 'ms', 2)} |",
                    f"| End-to-End Latency p50 | {bm['e2e_latency_s']['p50']:.3f} s | {m['e2e_latency_s']['p50']:.3f} s | {_fmt_delta_num(bm['e2e_latency_s']['p50'], m['e2e_latency_s']['p50'], 's', 3)} |",
                    f"| End-to-End Latency p95 | {bm['e2e_latency_s']['p95']:.3f} s | {m['e2e_latency_s']['p95']:.3f} s | {_fmt_delta_num(bm['e2e_latency_s']['p95'], m['e2e_latency_s']['p95'], 's', 3)} |",
                    "",
                ]
            )

    lines.extend(
        [
            "## Failures & Edge Cases",
            "",
        ]
    )

    failures = []
    for r in summary["results"]:
        failed_reasons = []
        if r["error"]:
            failed_reasons.append(f"error={r['error']}")
        if r["category"] != "unanswerable":
            if not r["retrieval_hit"]:
                failed_reasons.append(
                    f"retrieval miss (expected {r['expected_source']} pages {r['expected_pages']}, got {r['retrieved_pairs']})"
                )
            if not r["keyword_match"]:
                failed_reasons.append(f"missing keywords {r['missing_keywords']}")
            if not r["citation_correct"]:
                failed_reasons.append(
                    f"citation mismatch (expected {r['expected_pages']}, cited {r['cited_pages']})"
                )
        else:
            if not r["refusal_correct"]:
                failed_reasons.append("did not refuse / state answer not in documents")

        if failed_reasons:
            failures.append((r, failed_reasons))

    if not failures:
        lines.append("None — all 25 questions passed every check.")
    else:
        for r, reasons in failures:
            ans_preview = r["final_answer"].replace("\n", " ")[:220]
            lines.append(
                f"- **{r['id']}** (`{r['category']}`): {'; '.join(reasons)}. "
                f"Answer preview: `{ans_preview}`"
            )

    lines.extend(
        [
            "",
            "## Per-Question Results",
            "",
            "| ID | Category | Retrieval | Keywords | Citation | Refusal | E2E (s) | Tools Used |",
            "| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
        ]
    )

    for r in summary["results"]:
        ret_s = "-" if r["retrieval_hit"] is None else ("PASS" if r["retrieval_hit"] else "FAIL")
        kw_s = "-" if r["keyword_match"] is None else ("PASS" if r["keyword_match"] else "FAIL")
        cit_s = "-" if r["citation_correct"] is None else ("PASS" if r["citation_correct"] else "FAIL")
        ref_s = "-" if r["refusal_correct"] is None else ("PASS" if r["refusal_correct"] else "FAIL")
        tools_s = ", ".join(tc["name"] or "?" for tc in r["tool_calls"]) or "none"
        lines.append(
            f"| {r['id']} | {r['category']} | {ret_s} | {kw_s} | {cit_s} | {ref_s} | {r['e2e_latency_s']:.3f} | {tools_s} |"
        )

    lines.append("")
    with open(report_md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run offline RAG agent evaluation.")
    parser.add_argument("--out-json", type=Path, default=RESULTS_JSON_PATH)
    parser.add_argument("--out-md", type=Path, default=REPORT_MD_PATH)
    args = parser.parse_args()

    summary = run_evaluation(results_json_path=args.out_json, report_md_path=args.out_md)
    m = summary["metrics"]
    print("\n=== EVALUATION SUMMARY ===")
    print(f"Retrieval Hit Rate:    {m['retrieval_hit_rate']['passed']}/{m['retrieval_hit_rate']['total']} ({m['retrieval_hit_rate']['pct']:.2f}%)")
    print(f"Answer Keyword Match:  {m['keyword_match_rate']['passed']}/{m['keyword_match_rate']['total']} ({m['keyword_match_rate']['pct']:.2f}%)")
    print(f"Citation Correctness:  {m['citation_correctness']['passed']}/{m['citation_correctness']['total']} ({m['citation_correctness']['pct']:.2f}%)")
    print(f"Refusal Correctness:   {m['refusal_correctness']['passed']}/{m['refusal_correctness']['total']} ({m['refusal_correctness']['pct']:.2f}%)")
    print(f"Retrieval Latency:     p50={m['retrieval_latency_ms']['p50']:.2f}ms, p95={m['retrieval_latency_ms']['p95']:.2f}ms")
    print(f"End-to-End Latency:    p50={m['e2e_latency_s']['p50']:.3f}s, p95={m['e2e_latency_s']['p95']:.3f}s")
    print(f"Report written to:     {args.out_md}")
