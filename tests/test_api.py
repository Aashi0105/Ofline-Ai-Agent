import uuid
from pathlib import Path

import chromadb
from fastapi.testclient import TestClient
import pytest

import agent
from api import service
from api.main import app
from tests.conftest import FakeEmbeddingFunction, create_pdf


@pytest.fixture()
def api_client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    chroma_client = chromadb.EphemeralClient()
    col_name = f"test_api_{uuid.uuid4().hex[:8]}"
    col = chroma_client.create_collection(
        name=col_name,
        embedding_function=FakeEmbeddingFunction(),
    )
    monkeypatch.setattr(agent, "collection", col)
    monkeypatch.setattr(service, "DATA_DIR", tmp_path / "data")
    yield TestClient(app)
    chroma_client.delete_collection(name=col_name)


def test_health_endpoint(api_client: TestClient) -> None:
    res = api_client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["offline"] is True
    assert "status" in body
    assert "ollama_reachable" in body
    assert body["documents_chunks"] == 0


def test_documents_upload_list_delete(api_client: TestClient, tmp_path: Path) -> None:
    pdf_path = create_pdf(
        tmp_path / "notes.pdf",
        ["Observatory primary mirror uses silver coating.", "Second page facts."],
    )

    with pdf_path.open("rb") as f:
        upload_res = api_client.post(
            "/documents",
            files={"file": ("notes.pdf", f, "application/pdf")},
        )
    assert upload_res.status_code == 201
    uploaded = upload_res.json()
    assert uploaded["id"] == "notes.pdf"
    assert uploaded["pages"] == 2
    assert uploaded["chunks"] == 2

    list_res = api_client.get("/documents")
    assert list_res.status_code == 200
    docs = list_res.json()
    assert len(docs) == 1
    assert docs[0]["id"] == "notes.pdf"

    del_res = api_client.delete("/documents/notes.pdf")
    assert del_res.status_code == 200
    assert del_res.json()["chunks_removed"] == 2

    assert api_client.get("/documents").json() == []
    assert api_client.delete("/documents/notes.pdf").status_code == 404


def test_upload_rejects_non_pdf(api_client: TestClient) -> None:
    res = api_client.post(
        "/documents",
        files={"file": ("bad.txt", b"hello", "text/plain")},
    )
    assert res.status_code == 400


def test_chat_endpoint_with_rag_citations(
    api_client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    pdf_path = create_pdf(
        tmp_path / "glider.pdf",
        ["Pelagic-7 glider acoustic beacon pings at 12.0 kHz."],
    )
    with pdf_path.open("rb") as f:
        assert api_client.post("/documents", files={"file": ("glider.pdf", f, "application/pdf")}).status_code == 201

    turns = [
        {
            "message": {
                "role": "assistant",
                "tool_calls": [
                    {
                        "function": {
                            "name": "search_documents",
                            "arguments": {"query": "Pelagic-7 glider acoustic beacon pings 12.0 kHz"},
                        }
                    }
                ],
            }
        },
        {
            "message": {
                "role": "assistant",
                "content": "The acoustic beacon pings at 12.0 kHz.",
            }
        },
    ]

    def fake_chat(**kwargs):
        return turns.pop(0)

    monkeypatch.setattr(agent.ollama, "chat", fake_chat)

    res = api_client.post("/chat", json={"question": "At what frequency does the beacon ping?"})
    assert res.status_code == 200
    body = res.json()
    assert "12.0 kHz" in body["answer"]
    assert "Sources: glider.pdf (Page 1)" in body["answer"]
    assert body["tools_used"] == ["search_documents"]
    assert body["latency_ms"] >= 0
    assert len(body["citations"]) >= 1
    assert body["citations"][0]["file"] == "glider.pdf"
    assert body["citations"][0]["page"] == 1
    assert "Pelagic-7" in body["citations"][0]["snippet"]


def test_chat_endpoint_empty_retrieval_refuses_without_second_call(
    api_client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    pdf_path = create_pdf(
        tmp_path / "glider.pdf",
        ["Pelagic-7 glider acoustic beacon pings at 12.0 kHz."],
    )
    with pdf_path.open("rb") as f:
        assert api_client.post("/documents", files={"file": ("glider.pdf", f, "application/pdf")}).status_code == 201

    calls = 0

    def fake_chat(**kwargs):
        nonlocal calls
        calls += 1
        if calls == 1:
            return {
                "message": {
                    "role": "assistant",
                    "tool_calls": [
                        {
                            "function": {
                                "name": "search_documents",
                                "arguments": {"query": "quantum warp engine"},
                            }
                        }
                    ],
                }
            }
        raise AssertionError("Second LLM call should not occur when nothing relevant was retrieved")

    monkeypatch.setattr(agent.ollama, "chat", fake_chat)

    res = api_client.post("/chat", json={"question": "What is the warp speed?"})
    assert res.status_code == 200
    body = res.json()
    assert calls == 1
    assert body["answer"] == "I could not find this in the uploaded documents."
    assert body["citations"] == []
    assert body["tools_used"] == ["search_documents"]


def test_cors_allows_localhost_3000(api_client: TestClient) -> None:
    res = api_client.options(
        "/health",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert res.status_code == 200
    assert res.headers.get("access-control-allow-origin") == "http://localhost:3000"


def test_api_chat_passes_temperature_and_seed_only_when_set(
    api_client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen_options: list[dict] = []

    def fake_chat(**kwargs):
        seen_options.append(dict(kwargs.get("options", {})))
        return {"message": {"role": "assistant", "content": "ok"}}

    monkeypatch.setattr(agent.ollama, "chat", fake_chat)

    monkeypatch.delenv("RAG_TEMPERATURE", raising=False)
    monkeypatch.delenv("RAG_SEED", raising=False)
    res_default = api_client.post("/chat", json={"question": "Hello"})
    assert res_default.status_code == 200

    monkeypatch.setenv("RAG_TEMPERATURE", "0")
    monkeypatch.setenv("RAG_SEED", "42")
    res_override = api_client.post("/chat", json={"question": "Hello again"})
    assert res_override.status_code == 200

    assert seen_options[0] == {"num_predict": agent.MAX_TOKENS}
    assert seen_options[1] == {
        "num_predict": agent.MAX_TOKENS,
        "temperature": 0.0,
        "seed": 42,
    }
