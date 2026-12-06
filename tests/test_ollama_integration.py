import pytest
import chromadb
from chromadb.utils.embedding_functions import OllamaEmbeddingFunction

import agent


@pytest.mark.integration
def test_ollama_embeddings_and_agent_loop(tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:
    """End-to-end check against a live local Ollama server (skipped by default)."""
    ef = OllamaEmbeddingFunction(
        url="http://localhost:11434/api/embeddings",
        model_name="nomic-embed-text",
    )
    client = chromadb.PersistentClient(path=str(tmp_path / "chroma_integration"))
    col = client.get_or_create_collection(name="documents", embedding_function=ef)
    col.add(
        documents=["The integration test passcode is COBALT-77."],
        metadatas=[{"source": "integration.pdf", "page": 1}],
        ids=["int_1"],
    )
    monkeypatch.setattr(agent, "collection", col)

    out = agent.search_documents("integration test passcode")
    assert "COBALT-77" in out
    assert "(Source: Page 1)" in out

    agent.run_agent("What is the integration test passcode in the document?")
