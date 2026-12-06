import ast
import io
import math
import operator
import os
import re
from typing import Any

import chromadb
from chromadb.config import Settings
from chromadb.utils.embedding_functions import OllamaEmbeddingFunction
import pandas as pd

OLLAMA_EMBED_URL = "http://localhost:11434/api/embeddings"
EMBED_MODEL = "nomic-embed-text"
CHAT_MODEL = "llama3.2:3b"

# Default top-k increased from 2 to 4 to capture multi-page facts in one call.
DEFAULT_N_RESULTS = int(os.environ.get("RAG_N_RESULTS", "4"))

# For unit-normalized nomic-embed-text vectors under ChromaDB's squared L2 metric
# (d^2 = 2 * (1 - cos_sim)), 0.60 corresponds to cosine similarity >= 0.70.
# Relevant chunks typically score ~0.10-0.50, while off-topic chunks score ~0.65+.
DEFAULT_MAX_DISTANCE = float(os.environ.get("RAG_MAX_DISTANCE", "0.60"))

NEAR_DUPLICATE_THRESHOLD = 0.85
EMPTY_RETRIEVAL_MESSAGE = "No relevant documents found."
REFUSAL_ANSWER = "I could not find this in the uploaded documents."

SYSTEM_PROMPT = (
    "You are a helpful offline AI assistant. Use tools ONLY when needed: "
    "use `safe_calculator` for arithmetic with numbers, `inspect_dataset` for CSV files "
    "(for CSVs in the web UI, use path 'data/data.csv'), and `search_documents` for ANY "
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


def retrieve_documents(
    collection: Any,
    query: str,
    n_results: int = DEFAULT_N_RESULTS,
    max_distance: float | None = DEFAULT_MAX_DISTANCE,
) -> list[dict[str, Any]]:
    """Query ChromaDB, filter out chunks above max_distance, and deduplicate results."""
    results = collection.query(
        query_texts=[query],
        n_results=n_results,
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
                "snippet": str(doc).strip(),
                "distance": dist,
            }
        )

    return deduplicate_chunks(filtered)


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


def inspect_dataset(csv_path: str) -> str:
    """Read a CSV file and return schema info, head rows, and summary statistics."""
    try:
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
                "Reads a CSV file and returns its columns, data types, and statistics. "
                "Use when the user asks about a dataset or CSV file."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "csv_path": {
                        "type": "string",
                        "description": "Path to the CSV file, e.g. 'data/data.csv'",
                    }
                },
                "required": ["csv_path"],
            },
        },
    },
]
