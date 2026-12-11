import logging
import os
import sys
import time
import urllib.request
import json
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import agent  # noqa: E402
import tools  # noqa: E402

DATA_DIR = REPO_ROOT / "data"
OLLAMA_TAGS_URL = "http://localhost:11434/api/tags"
MAX_TOOL_ITERATIONS = 10

SYSTEM_PROMPT = tools.SYSTEM_PROMPT


def list_documents() -> list[dict[str, Any]]:
    """Return ingested PDFs grouped by document ID (filename)."""
    return tools.list_documents(agent.collection)


def save_and_ingest_pdf(filename: str, content: bytes) -> dict[str, Any]:
    """Save an uploaded PDF to data/ and ingest it into agent.collection."""
    return tools.ingest_pdf_bytes(
        agent.collection,
        filename,
        content,
        data_dir=DATA_DIR,
    )


def delete_document_chunks(doc_id: str) -> int:
    """Delete all chunks matching doc_id from ChromaDB. Returns count removed."""
    return tools.delete_document_chunks(
        agent.collection,
        doc_id,
        data_dir=DATA_DIR,
    )


def check_health() -> dict[str, Any]:
    """Check ChromaDB chunk count and local Ollama availability (localhost only)."""
    chunks_count = agent.collection.count()
    ollama_reachable = False
    models: list[str] = []

    try:
        req = urllib.request.Request(OLLAMA_TAGS_URL, method="GET")
        with urllib.request.urlopen(req, timeout=2.0) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
            models = [m.get("name", "") for m in payload.get("models", []) if m.get("name")]
            ollama_reachable = True
    except Exception:
        ollama_reachable = False

    has_chat = any(m == "llama3.2:3b" or m.startswith("llama3.2:3b") for m in models)
    has_embed = any(m == "nomic-embed-text" or m.startswith("nomic-embed-text:") for m in models)
    ready = ollama_reachable and has_chat and has_embed

    return {
        "status": "ok" if ready else "degraded",
        "offline": True,
        "ollama_reachable": ollama_reachable,
        "models_available": models,
        "required_models_ready": ready,
        "documents_chunks": chunks_count,
    }


def _search_with_citations(query: str) -> tuple[str, list[dict[str, Any]]]:
    """Execute retrieval against agent.collection and return formatted text + structured citations."""
    items = tools.retrieve_documents(agent.collection, query)
    formatted = tools.format_retrieval_results(items)
    citations = [
        {
            "file": item["file"],
            "page": item["page"],
            "snippet": item["snippet"],
        }
        for item in items
    ]
    return formatted, citations


def run_chat(question: str) -> dict[str, Any]:
    """Run the agentic tool-calling loop reusing agent.py tools and schemas."""
    t_start = time.perf_counter()
    logging.info(f"API User Query: {question}")

    messages: list[dict[str, Any]] = [
        {"role": "system", "content": tools.build_system_prompt(agent.collection)},
        {"role": "user", "content": question},
    ]

    tools_used: list[str] = []
    citations: list[dict[str, Any]] = []
    seen_citations: set[tuple[str, str, str]] = set()
    retrieved_sources: list[tuple[str, Any]] = []
    retrieved_snippets: list[str] = []
    final_answer = ""

    for _ in range(MAX_TOOL_ITERATIONS):
        response = agent.ollama.chat(
            model=tools.CHAT_MODEL,
            messages=messages,
            tools=agent.tools_schema,
            keep_alive=tools.OLLAMA_KEEP_ALIVE,
            options=tools.get_chat_options(tools.MAX_TOKENS),
        )
        assistant_message = response["message"]
        messages.append(assistant_message)

        if assistant_message.get("tool_calls"):
            empty_search_only = False
            for tool in assistant_message["tool_calls"]:
                tool_name = tool["function"]["name"]
                tool_args = tool["function"]["arguments"]
                tools_used.append(tool_name)
                logging.info(f"API Tool Used: {tool_name} | Args: {tool_args}")

                if tool_name == "safe_calculator":
                    tool_result = agent.safe_calculator(tool_args["expression"])
                elif tool_name == "search_documents":
                    tool_result, found_citations = _search_with_citations(tool_args["query"])
                    obs_snippets = [cit["snippet"] for cit in found_citations]
                    missing_ids = (
                        tools.find_missing_identifiers(question, obs_snippets)
                        if obs_snippets
                        else []
                    )
                    if found_citations and not missing_ids:
                        for cit in found_citations:
                            retrieved_sources.append((cit["file"], cit["page"]))
                            retrieved_snippets.append(cit["snippet"])
                            key = (cit["file"], str(cit["page"]), cit["snippet"])
                            if key not in seen_citations:
                                seen_citations.add(key)
                                citations.append(cit)
                    else:
                        if missing_ids:
                            logging.warning(
                                f"API Missing question identifier(s) {missing_ids} in retrieved chunks; returning refusal."
                            )
                        if not retrieved_sources:
                            empty_search_only = True
                elif tool_name == "inspect_dataset":
                    tool_result = agent.inspect_dataset(
                        tool_args.get("filename") or tool_args.get("csv_path") or ""
                    )
                else:
                    tool_result = "Error: Unknown tool"

                logging.info(f"API Tool Result: {tool_result}")
                messages.append(
                    {"role": "tool", "name": tool_name, "content": tool_result}
                )

            if empty_search_only:
                final_answer = tools.REFUSAL_ANSWER
                logging.info(f"API Final Answer: {final_answer}")
                break
        elif assistant_message.get("content"):
            raw_answer = assistant_message["content"]
            if retrieved_snippets:
                grounded, reason = tools.check_answer_grounding(raw_answer, retrieved_snippets)
                if not grounded:
                    logging.warning(
                        f"API Grounding check rejected answer ({reason}); draft={raw_answer!r}; returning refusal."
                    )
                    final_answer = tools.REFUSAL_ANSWER
                    citations = []
                    logging.info(f"API Final Answer: {final_answer}")
                    break
            final_answer = tools.append_sources_to_answer(raw_answer, retrieved_sources)
            logging.info(f"API Final Answer: {final_answer}")
            break
        else:
            break

    latency_ms = round((time.perf_counter() - t_start) * 1000.0, 2)
    return {
        "answer": final_answer,
        "citations": citations,
        "tools_used": tools_used,
        "latency_ms": latency_ms,
    }
