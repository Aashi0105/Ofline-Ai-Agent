import ast
import io
import logging
import math
import operator
import os
from pathlib import Path
import re
from typing import Any

import chromadb
from chromadb.config import Settings
from chromadb.utils.embedding_functions import OllamaEmbeddingFunction
import pandas as pd

from ingest import extract_pdf_chunks

REPO_ROOT = Path(__file__).resolve().parent
DATA_DIR = REPO_ROOT / "data"
CSV_UPLOADS_DIR = DATA_DIR / "uploads"

OLLAMA_EMBED_URL = "http://localhost:11434/api/embeddings"
EMBED_MODEL = "nomic-embed-text"
CHAT_MODEL = "llama3.2:3b"

# Default top-k increased from 2 to 4 to capture multi-page facts in one call.
DEFAULT_N_RESULTS = int(os.environ.get("RAG_N_RESULTS", "4"))
CANDIDATE_POOL_SIZE = int(os.environ.get("RAG_CANDIDATE_POOL_SIZE", "10"))

# For unit-normalized nomic-embed-text vectors under ChromaDB's squared L2 metric
# (d^2 = 2 * (1 - cos_sim)), 0.60 corresponds to cosine similarity >= 0.70.
# Relevant chunks typically score ~0.10-0.50, while off-topic chunks score ~0.65+.
DEFAULT_MAX_DISTANCE = float(os.environ.get("RAG_MAX_DISTANCE", "0.60"))

NEAR_DUPLICATE_THRESHOLD = 0.85
EMPTY_RETRIEVAL_MESSAGE = "No relevant documents found."
REFUSAL_ANSWER = "I could not find this in the uploaded documents."

# Safe latency defaults (chosen without tuning against eval questions):
# - OLLAMA_KEEP_ALIVE: keep llama3.2:3b loaded in memory between requests.
# - MAX_CHUNK_CHARS: cap each retrieved chunk sent to the LLM to limit CPU prompt-eval time.
# - MAX_TOKENS: cap generated tokens per turn via Ollama num_predict to prevent verbose output.
OLLAMA_KEEP_ALIVE = os.environ.get("OLLAMA_KEEP_ALIVE", "10m")
MAX_CHUNK_CHARS = int(os.environ.get("RAG_MAX_CHUNK_CHARS", "600"))
MAX_TOKENS = int(os.environ.get("RAG_MAX_TOKENS", "256"))


def get_chat_options(max_tokens: int | None = None) -> dict[str, Any]:
    """Return Ollama chat generation options, passing RAG_TEMPERATURE/RAG_SEED only when set."""
    options: dict[str, Any] = {
        "num_predict": MAX_TOKENS if max_tokens is None else max_tokens,
    }
    raw_temp = os.environ.get("RAG_TEMPERATURE", "").strip()
    if raw_temp != "":
        options["temperature"] = float(raw_temp)
    raw_seed = os.environ.get("RAG_SEED", "").strip()
    if raw_seed != "":
        options["seed"] = int(raw_seed)
    return options

SYSTEM_PROMPT = (
    "You are a helpful offline AI assistant. Use tools ONLY when needed: "
    "use `safe_calculator` for arithmetic with numbers, `inspect_dataset` for CSV files "
    "(pass only a filename from data/uploads/, never a raw path), and `search_documents` for ANY "
    "question about uploaded documents, facilities, specifications, guides, or policies "
    "— do NOT answer document-specific questions from memory without calling `search_documents`. "
    "For general conversational or broad world-knowledge questions, answer directly without tools. "
    "When answering document questions: "
    "(1) Answer ONLY using facts explicitly present in the retrieved context; never guess or invent details. "
    "(2) If the retrieved context does not contain the answer, reply: "
    f"\"{REFUSAL_ANSWER}\""
)

ALLOWED_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
}
MAX_EXPONENT = 1000
MAX_POWER_LOG10 = 300


def get_chroma_collection(
    db_path: str = "./chroma_db",
    collection_name: str = "documents",
):
    """Create or open a persistent ChromaDB collection using local nomic-embed-text embeddings."""
    ollama_ef = OllamaEmbeddingFunction(
        url=OLLAMA_EMBED_URL,
        model_name=EMBED_MODEL,
    )
    chroma_client = chromadb.PersistentClient(
        path=db_path,
        settings=Settings(anonymized_telemetry=False),
    )
    return chroma_client.get_or_create_collection(
        name=collection_name,
        embedding_function=ollama_ef,
    )


def safe_calculator(expression: str) -> str:
    """Safely evaluate an arithmetic AST expression with numeric constants and power bounds."""
    try:
        tree = ast.parse(expression, mode="eval")

        def _eval(node: ast.AST) -> int | float:
            if isinstance(node, ast.Constant):
                if isinstance(node.value, bool) or not isinstance(node.value, (int, float)):
                    raise ValueError("Only numeric constants are supported")
                return node.value
            if isinstance(node, ast.BinOp):
                left = _eval(node.left)
                right = _eval(node.right)
                if isinstance(node.op, ast.Pow):
                    if abs(right) > MAX_EXPONENT:
                        raise ValueError("Exponent too large")
                    if (
                        left != 0
                        and abs(right) > 1
                        and abs(right) * abs(math.log10(abs(left))) > MAX_POWER_LOG10
                    ):
                        raise ValueError("Power result exceeds safe bounds")
                return ALLOWED_OPERATORS[type(node.op)](left, right)
            if isinstance(node, ast.UnaryOp):
                return ALLOWED_OPERATORS[type(node.op)](_eval(node.operand))
            raise ValueError("Unsupported")

        return str(_eval(tree.body))
    except Exception as e:
        return f"Error calculating: {e}"


def _normalize_text(text: str) -> str:
    return " ".join(text.lower().split())


def _token_set(norm_text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", norm_text))


def _jaccard_similarity(a: set[str], b: set[str]) -> float:
    if not a and not b:
        return 1.0
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def _overlap_ratio(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / min(len(a), len(b))


def deduplicate_chunks(
    items: list[dict[str, Any]],
    near_dup_threshold: float = NEAR_DUPLICATE_THRESHOLD,
) -> list[dict[str, Any]]:
    """Remove exact, substring, and near-duplicate chunks while preserving retrieval order."""
    kept: list[dict[str, Any]] = []
    kept_norms: list[str] = []
    kept_tokens: list[set[str]] = []

    for item in items:
        norm = _normalize_text(str(item.get("snippet", "")))
        if not norm:
            continue
        tokens = _token_set(norm)

        is_dup = False
        for existing_norm, existing_tokens in zip(kept_norms, kept_tokens):
            if norm == existing_norm or norm in existing_norm or existing_norm in norm:
                is_dup = True
                break
            if _jaccard_similarity(tokens, existing_tokens) >= near_dup_threshold:
                is_dup = True
                break
            if (
                min(len(tokens), len(existing_tokens)) >= 4
                and _overlap_ratio(tokens, existing_tokens) >= near_dup_threshold
            ):
                is_dup = True
                break

        if not is_dup:
            kept.append(item)
            kept_norms.append(norm)
            kept_tokens.append(tokens)

    return kept


_RERANK_STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "can", "did", "do",
    "does", "for", "from", "how", "in", "is", "it", "its", "may", "must",
    "of", "on", "or", "that", "the", "this", "to", "was", "were", "what",
    "when", "where", "which", "who", "why", "with",
}

_IDENTIFIER_PATTERN = re.compile(
    r"\b(?=[A-Za-z0-9.-]*[\d-])[A-Za-z0-9]+(?:[.-][A-Za-z0-9]+)*\b"
)


def extract_identifiers(text: str) -> list[str]:
    """Extract unique tokens containing digits or hyphens (e.g. Pelagic-8, LTO-9) in order."""
    if not text:
        return []
    cleaned = re.sub(r"'s\b", "", text)
    seen: set[str] = set()
    identifiers: list[str] = []
    for tok in _IDENTIFIER_PATTERN.findall(cleaned):
        key = tok.lower()
        if key not in seen:
            seen.add(key)
            identifiers.append(tok)
    return identifiers


def _identifier_matches_text(identifier: str, text: str) -> bool:
    """Return True if an identifier appears in text (exact for codes/numbers, flexible for lowercase hyphenated words)."""
    if not text:
        return False
    id_low = identifier.lower()
    text_low = text.lower()
    if any(ch.isdigit() or ch.isupper() for ch in identifier):
        return bool(
            re.search(rf"(?<![a-z0-9.-]){re.escape(id_low)}(?![a-z0-9.-])", text_low)
        )
    parts = [re.escape(part) for part in id_low.split("-")]
    pattern = rf"\b{'[- ]'.join(parts)}s?\b"
    return bool(re.search(pattern, text_low))


def find_missing_identifiers(
    query: str,
    candidates: list[dict[str, Any]] | list[str],
) -> list[str]:
    """Return query identifiers that appear in none of the candidate snippets/texts."""
    identifiers = extract_identifiers(query)
    if not identifiers:
        return []
    texts = [
        str(item.get("snippet", "")) if isinstance(item, dict) else str(item)
        for item in candidates
    ]
    missing: list[str] = []
    for ident in identifiers:
        if not any(_identifier_matches_text(ident, txt) for txt in texts):
            missing.append(ident)
    return missing


def _content_terms(text: str) -> set[str]:
    tokens = re.findall(r"[a-z0-9]+", text.lower())
    return {
        tok
        for tok in tokens
        if tok not in _RERANK_STOPWORDS and (len(tok) > 1 or tok.isdigit())
    }


def rerank_candidates(
    query: str,
    candidates: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Deterministically rerank candidates by vector similarity + term overlap + strong identifier match."""
    if not candidates:
        return []

    query_terms = _content_terms(query)
    query_ids = extract_identifiers(query)

    scored: list[tuple[float, float, int, dict[str, Any]]] = []
    for idx, item in enumerate(candidates):
        snippet = str(item.get("snippet", ""))
        dist = item.get("distance")
        vector_sim = (
            1.0 / (1.0 + max(0.0, float(dist))) if dist is not None else 0.5
        )
        chunk_terms = _content_terms(snippet)
        term_overlap = (
            len(query_terms & chunk_terms) / len(query_terms) if query_terms else 0.0
        )
        matched_ids = sum(
            1 for ident in query_ids if _identifier_matches_text(ident, snippet)
        )
        id_ratio = matched_ids / len(query_ids) if query_ids else 0.0

        score = vector_sim + 0.25 * term_overlap + 1.0 * id_ratio
        ranked_item = dict(item)
        ranked_item["rerank_score"] = round(score, 6)
        sort_dist = float(dist) if dist is not None else 999.0
        scored.append((-score, sort_dist, idx, ranked_item))

    scored.sort(key=lambda row: (row[0], row[1], row[2]))
    return [row[3] for row in scored]


def retrieve_documents(
    collection: Any,
    query: str,
    n_results: int = DEFAULT_N_RESULTS,
    max_distance: float | None = DEFAULT_MAX_DISTANCE,
    candidate_k: int = CANDIDATE_POOL_SIZE,
) -> list[dict[str, Any]]:
    """Fetch top candidates, filter by distance, refuse missing identifiers, rerank, and deduplicate."""
    if n_results <= 0:
        return []

    fetch_k = max(n_results, candidate_k)
    if hasattr(collection, "count"):
        try:
            total_docs = collection.count()
        except Exception:
            total_docs = None
        if total_docs == 0:
            return []
        if isinstance(total_docs, int) and total_docs > 0:
            fetch_k = min(fetch_k, total_docs)

    results = collection.query(
        query_texts=[query],
        n_results=fetch_k,
        include=["documents", "metadatas", "distances"],
    )

    docs = results.get("documents", [[]])[0] if results.get("documents") else []
    metas = results.get("metadatas", [[]])[0] if results.get("metadatas") else []
    dists = results.get("distances", [[]])[0] if results.get("distances") else []

    if not docs:
        return []

    if not dists or len(dists) != len(docs):
        dists = [None] * len(docs)
    if not metas or len(metas) != len(docs):
        metas = [{}] * len(docs)

    filtered: list[dict[str, Any]] = []
    for doc, meta, dist in zip(docs, metas, dists):
        if max_distance is not None and dist is not None and dist > max_distance:
            continue
        meta_dict = meta or {}
        source = str(meta_dict.get("source") or "Unknown")
        file_name = os.path.basename(source) or source
        page_num = meta_dict.get("page", "Unknown")
        filtered.append(
            {
                "file": file_name,
                "source": source,
                "page": page_num,
                "snippet": str(doc).strip()[:MAX_CHUNK_CHARS],
                "distance": dist,
            }
        )

    if not filtered:
        return []

    missing_ids = find_missing_identifiers(query, filtered)
    if missing_ids:
        logging.warning(
            f"Missing query identifier(s) {missing_ids} in retrieved candidates; treating as not found."
        )
        return []

    reranked = rerank_candidates(query, filtered)
    return deduplicate_chunks(reranked)[:n_results]


def format_retrieval_results(items: list[dict[str, Any]]) -> str:
    """Format retrieved chunks with both filename and page citations."""
    if not items:
        return EMPTY_RETRIEVAL_MESSAGE
    blocks = [
        f"Content: {item['snippet']}\n(Source: {item['file']}, Page {item['page']})"
        for item in items
    ]
    return "\n\n".join(blocks)


def extract_sources_from_observation(observation: str) -> list[tuple[str, str]]:
    """Extract unique (file, page) pairs in order of appearance from a search_documents observation."""
    if not observation or observation.strip() == EMPTY_RETRIEVAL_MESSAGE:
        return []
    seen: set[tuple[str, str]] = set()
    sources: list[tuple[str, str]] = []
    for match in re.finditer(r"^\(Source:\s*(.+?),\s*Page\s+([^)]+)\)\s*$", observation, flags=re.MULTILINE):
        file_name = match.group(1).strip()
        page_str = match.group(2).strip()
        key = (file_name, page_str)
        if key not in seen:
            seen.add(key)
            sources.append(key)
    return sources


def format_sources_line(sources: list[tuple[str, int | str]]) -> str:
    """Format unique (file, page) pairs into a deterministic Sources line."""
    unique: list[tuple[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for file_name, page in sources:
        key = (str(file_name).strip(), str(page).strip())
        if key not in seen:
            seen.add(key)
            unique.append(key)
    if not unique:
        return ""
    joined = ", ".join(f"{file_name} (Page {page})" for file_name, page in unique)
    return f"Sources: {joined}"


def append_sources_to_answer(answer: str, sources: list[tuple[str, int | str]]) -> str:
    """Append a deterministic Sources line to a final answer when sources exist."""
    sources_line = format_sources_line(sources)
    if not sources_line:
        return answer
    return f"{answer.rstrip()}\n\n{sources_line}"


def extract_snippets_from_observation(observation: str) -> list[str]:
    """Extract chunk text bodies from a formatted search_documents observation."""
    if not observation or observation.strip() == EMPTY_RETRIEVAL_MESSAGE:
        return []
    snippets: list[str] = []
    for block in re.split(r"\n\n+", observation.strip()):
        cleaned = re.sub(r"^Content:\s*", "", block.strip())
        cleaned = re.sub(r"\n\(Source:[^\n]+\)\s*$", "", cleaned).strip()
        if cleaned:
            snippets.append(cleaned)
    return snippets


def is_grounding_check_enabled() -> bool:
    """Return True unless RAG_GROUNDING_CHECK disables deterministic grounding verification."""
    val = os.environ.get("RAG_GROUNDING_CHECK", "true").strip().lower()
    return val not in {"0", "false", "no", "off"}


_NON_ENTITY_CAPITALIZED = {
    "note",
    "page",
    "source",
    "sources",
    "section",
    "table",
    "figure",
}


def _normalize_grounding_text(text: str) -> str:
    """Symmetrically normalize text for deterministic grounding checks."""
    norm = text.lower()
    norm = re.sub(r"(?<=\d),(?=\d)", "", norm)
    norm = re.sub(r"\s+", " ", norm)
    norm = re.sub(r"(?<![\d.])0(\d:\d{2})(?![:\d])", r"\1", norm)
    return norm


def check_answer_grounding(
    answer: str,
    retrieved_snippets: list[str],
    enabled: bool | None = None,
) -> tuple[bool, str]:
    """Deterministically verify numbers and technical/named terms in answer exist in retrieved chunks."""
    use_check = is_grounding_check_enabled() if enabled is None else enabled
    if not use_check:
        return True, "disabled"
    if not answer or answer.strip() == REFUSAL_ANSWER:
        return True, "ok"
    if not retrieved_snippets:
        return False, "no retrieved chunks available"

    context_raw = "\n".join(retrieved_snippets)
    context_lower = context_raw.lower()
    context_norm_nums = _normalize_grounding_text(context_raw)
    context_compact = re.sub(r"[\s,-]+", "", context_norm_nums)

    # Normalize horizontal whitespace to single spaces and strip leading list numbering
    norm_answer = re.sub(r"[ \t]+", " ", answer)
    cleaned_for_nums = re.sub(r"(?m)^\s*\d+[.)]\s+", "", norm_answer)
    ans_norm_nums = _normalize_grounding_text(cleaned_for_nums)

    # 1. Hyphenated / alphanumeric technical identifiers and number+unit tokens (e.g. Pelagic-8, 12.0kHz)
    tech_pattern = (
        r"\b[A-Za-z]+-[A-Za-z0-9]*\d[A-Za-z0-9-]*\b"
        r"|\b[A-Za-z]+\d+[A-Za-z0-9-]*\b"
        r"|\b\d+(?:\.\d+)?[A-Za-z]+\b"
    )
    num_unit_rx = re.compile(r"^(\d+(?:\.\d+)?)([a-z]+)$")
    tech_terms = re.findall(tech_pattern, norm_answer)
    for term in tech_terms:
        t_low = re.sub(r"'s$", "", term.lower()).rstrip("'\")]}.,;:")
        unit_match = num_unit_rx.match(t_low)
        if unit_match:
            num_part, unit_part = unit_match.group(1), unit_match.group(2)
            unit_rx = rf"(?<![0-9])(?<!\d\.){re.escape(num_part)}\s*{re.escape(unit_part)}(?![a-z0-9])"
            if not re.search(unit_rx, context_norm_nums):
                return False, f"unsupported technical term: {term}"
            continue

        t_compact = re.sub(r"[\s,-]+", "", t_low)
        bound_rx = rf"(?<![a-z0-9.-]){re.escape(t_low)}(?![a-z0-9.-])"
        compact_rx = rf"(?<![a-z0-9.]){re.escape(t_compact)}(?![a-z0-9.])"
        if not re.search(bound_rx, context_norm_nums) and not re.search(compact_rx, context_compact):
            return False, f"unsupported technical term: {term}"

    # 2. Standalone numbers (including decimals, negatives, time parts, thousands separators, trailing punctuation)
    # Strip technical identifiers already checked above so "-400" isn't read as -400
    without_tech = re.sub(tech_pattern, " ", ans_norm_nums)
    for num in re.findall(r"(?<![a-z0-9])(?<!\d\.)-?\d+(?:\.\d+)?(?![a-z0-9]|\.\d)", without_tech):
        num_bound_rx = rf"(?<![0-9])(?<!\d\.){re.escape(num)}(?![0-9]|\.\d)"
        if not re.search(num_bound_rx, context_norm_nums):
            return False, f"unsupported number: {num}"

    # 3. CamelCase identifiers (e.g. KelpWare) and all-caps acronyms (len >= 2)
    camel_terms = re.findall(r"\b[A-Z][a-z]+[A-Z][A-Za-z0-9]*\b", norm_answer)
    for term in camel_terms:
        if term.lower() not in context_lower:
            return False, f"unsupported identifier: {term}"

    acronyms = re.findall(r"\b[A-Z]{2,}(?:-\d+)?\b", norm_answer)
    for term in acronyms:
        if term.lower() not in context_lower:
            return False, f"unsupported acronym: {term}"

    # 4. Mid-sentence capitalized proper nouns / named entities
    for match in re.finditer(
        r"(?<![.!?:\n]\s)(?<!^)(?<!\n)(?<!-\s)(?<!\*\s)\b([A-Z][a-zA-Z0-9'-]{2,})\b",
        norm_answer,
    ):
        term = match.group(1)
        t_low = re.sub(r"'s$", "", term.lower()).rstrip("'")
        if t_low in _NON_ENTITY_CAPITALIZED:
            continue
        if t_low not in context_lower:
            return False, f"unsupported named entity: {term}"

    return True, "ok"


def search_documents_in_collection(
    collection: Any,
    query: str,
    n_results: int = DEFAULT_N_RESULTS,
    max_distance: float | None = DEFAULT_MAX_DISTANCE,
) -> str:
    """Retrieve, filter, deduplicate, and format document search observations."""
    try:
        items = retrieve_documents(
            collection,
            query,
            n_results=n_results,
            max_distance=max_distance,
        )
        return format_retrieval_results(items)
    except Exception as e:
        return f"Error searching documents: {e}"


def list_documents(collection: Any) -> list[dict[str, Any]]:
    """Return ingested PDFs grouped by document ID (filename)."""
    data = collection.get(include=["metadatas"])
    metadatas = data.get("metadatas") or []

    grouped: dict[str, dict[str, Any]] = {}
    for meta in metadatas:
        if not meta:
            continue
        source = str(meta.get("source") or "unknown")
        doc_id = os.path.basename(source) or source
        page = meta.get("page")

        entry = grouped.setdefault(
            doc_id,
            {
                "id": doc_id,
                "filename": doc_id,
                "source": doc_id,
                "pages_set": set(),
                "chunks": 0,
            },
        )
        entry["chunks"] += 1
        if isinstance(page, int):
            entry["pages_set"].add(page)

    results = []
    for doc_id in sorted(grouped):
        item = grouped[doc_id]
        results.append(
            {
                "id": item["id"],
                "filename": item["filename"],
                "source": item["source"],
                "pages": max(item["pages_set"]) if item["pages_set"] else 0,
                "chunks": item["chunks"],
            }
        )
    return results


def delete_document_chunks(
    collection: Any,
    doc_id: str,
    data_dir: Path | None = None,
) -> int:
    """Delete all chunks matching doc_id from ChromaDB (and its saved PDF if data_dir given)."""
    target_name = os.path.basename(doc_id).strip()
    if not target_name:
        return 0

    data = collection.get(include=["metadatas"])
    ids = data.get("ids") or []
    metadatas = data.get("metadatas") or []

    target_ids: list[str] = []
    for chunk_id, meta in zip(ids, metadatas):
        source = str((meta or {}).get("source") or "")
        if source == doc_id or source == target_name or os.path.basename(source) == target_name:
            target_ids.append(chunk_id)

    if target_ids:
        collection.delete(ids=target_ids)

    if data_dir is not None:
        disk_path = data_dir / target_name
        if disk_path.exists() and disk_path.is_file() and disk_path.suffix.lower() == ".pdf":
            disk_path.unlink()

    return len(target_ids)


def ingest_pdf_bytes(
    collection: Any,
    filename: str,
    content: bytes,
    data_dir: Path | None = None,
) -> dict[str, Any]:
    """Save an uploaded PDF and index its chunks with {source, page} metadata without wiping other PDFs."""
    safe_name = os.path.basename(filename).strip()
    if (
        not safe_name
        or ".." in safe_name
        or "/" in safe_name
        or "\\" in safe_name
        or ":" in safe_name
        or not safe_name.lower().endswith(".pdf")
    ):
        raise ValueError("Only .pdf files are supported.")
    if not content:
        raise ValueError("Uploaded PDF file is empty.")

    target_dir = data_dir if data_dir is not None else DATA_DIR
    # Replace only prior chunks/file for the same filename so other documents stay intact.
    delete_document_chunks(collection, safe_name, data_dir=target_dir)

    target_dir.mkdir(parents=True, exist_ok=True)
    save_path = target_dir / safe_name
    save_path.write_bytes(content)

    try:
        chunks, metadatas, ids, num_pages = extract_pdf_chunks(str(save_path))
        clean_metadatas = [
            {"source": safe_name, "page": int(meta["page"])}
            for meta in metadatas
        ]
        if chunks:
            collection.add(documents=chunks, metadatas=clean_metadatas, ids=ids)
    except Exception:
        if save_path.exists():
            save_path.unlink()
        raise

    return {
        "id": safe_name,
        "filename": safe_name,
        "pages": num_pages,
        "chunks": len(chunks),
    }


def list_uploaded_csvs(uploads_dir: Path | None = None) -> list[str]:
    """Return sorted CSV filenames currently stored inside data/uploads/."""
    base_dir = uploads_dir if uploads_dir is not None else CSV_UPLOADS_DIR
    if not base_dir.exists() or not base_dir.is_dir():
        return []
    return sorted(
        entry.name
        for entry in base_dir.iterdir()
        if entry.is_file() and entry.suffix.lower() == ".csv"
    )


def resolve_safe_csv_path(
    filename: str,
    uploads_dir: Path | None = None,
) -> Path:
    """Validate a CSV filename and resolve it strictly inside data/uploads/."""
    if not isinstance(filename, str):
        raise ValueError("CSV filename must be a string.")
    name = filename.strip()
    if not name:
        raise ValueError("CSV filename must not be empty.")
    if "\x00" in name:
        raise ValueError("Invalid CSV filename: null byte is not allowed.")
    if ".." in name:
        raise ValueError("Invalid CSV filename: '..' is not allowed.")
    if "/" in name or "\\" in name:
        raise ValueError("Invalid CSV filename: pass only a filename, not a path.")
    if ":" in name:
        raise ValueError("Invalid CSV filename: drive letters and colons are not allowed.")
    if Path(name).is_absolute() or Path(name).name != name:
        raise ValueError("Invalid CSV filename: pass only a filename inside data/uploads/.")
    if not name.lower().endswith(".csv"):
        raise ValueError("Invalid CSV filename: only .csv files are allowed.")

    base_dir = (uploads_dir if uploads_dir is not None else CSV_UPLOADS_DIR).resolve()
    resolved = (base_dir / name).resolve()
    if resolved.parent != base_dir:
        raise ValueError("Invalid CSV filename: path resolves outside data/uploads/.")
    return resolved


def save_uploaded_csv(
    filename: str,
    content: bytes,
    uploads_dir: Path | None = None,
) -> Path:
    """Validate filename and save uploaded CSV bytes into data/uploads/."""
    target_path = resolve_safe_csv_path(filename, uploads_dir=uploads_dir)
    target_path.parent.mkdir(parents=True, exist_ok=True)
    target_path.write_bytes(content)
    return target_path


def build_system_prompt(
    collection: Any | None = None,
    uploads_dir: Path | None = None,
) -> str:
    """Build the system prompt enriched with the currently available PDFs and CSVs."""
    doc_labels: list[str] = []
    if collection is not None:
        try:
            for doc in list_documents(collection):
                doc_labels.append(f"{doc['filename']} ({doc['pages']} pages)")
        except Exception:
            doc_labels = []

    csv_names = list_uploaded_csvs(uploads_dir=uploads_dir)
    docs_text = ", ".join(doc_labels) if doc_labels else "None"
    csvs_text = ", ".join(csv_names) if csv_names else "None"
    return (
        f"{SYSTEM_PROMPT}\n\n"
        f"Available uploaded documents: {docs_text}\n"
        f"Available CSV datasets in data/uploads/: {csvs_text}"
    )


def inspect_dataset(filename: str) -> str:
    """Read a CSV file from data/uploads/ by filename and return schema, head, and summary stats."""
    try:
        csv_path = resolve_safe_csv_path(filename)
        if not csv_path.is_file():
            raise FileNotFoundError(
                f"CSV file '{csv_path.name}' not found in data/uploads/."
            )
        df = pd.read_csv(csv_path)
        buffer = io.StringIO()
        df.info(buf=buffer)
        info_str = buffer.getvalue()
        describe_str = str(df.describe())
        head_str = str(df.head(3))
        return (
            f"Dataset Info:\n{info_str}\n\n"
            f"First 3 rows:\n{head_str}\n\n"
            f"Statistics:\n{describe_str}"
        )
    except Exception as e:
        return f"Error reading CSV: {e}"


tools_schema = [
    {
        "type": "function",
        "function": {
            "name": "safe_calculator",
            "description": (
                "Evaluates a mathematical expression. Use ONLY for math with numbers "
                "(like +, -, *, /). Do NOT use this tool for general knowledge questions or words."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "expression": {"type": "string", "description": "e.g. '25 * 4'"}
                },
                "required": ["expression"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_documents",
            "description": (
                "Searches the local offline document database for information related to the query. "
                "Returns relevant text snippets with source filenames and page numbers."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "The search query"}
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "inspect_dataset",
            "description": (
                "Reads a CSV file stored in data/uploads/ by filename (never a raw path) and "
                "returns its columns, data types, and statistics. "
                "Use when the user asks about an uploaded CSV dataset."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "filename": {
                        "type": "string",
                        "description": (
                            "Filename of a CSV in data/uploads/ (filename only, no directory path or traversal), "
                            "e.g. 'sales.csv'"
                        ),
                    }
                },
                "required": ["filename"],
            },
        },
    },
]
