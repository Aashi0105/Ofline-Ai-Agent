import logging
import uuid

import chromadb
import pytest

import agent
import tools
from tests.conftest import FakeEmbeddingFunction


def test_grounding_check_passes_supported_answer() -> None:
    snippets = [
        "Aurora Ridge Optical Observatory sits atop Mount Veridian at an elevation of 3,420 meters. "
        "Its Helios-400 spectrograph uses a protected silver coating."
    ]
    answer = (
        "The Aurora Ridge Optical Observatory sits at 3,420 meters and uses the Helios-400 "
        "spectrograph with protected silver."
    )
    ok, reason = tools.check_answer_grounding(answer, snippets, enabled=True)
    assert ok is True
    assert reason == "ok"


def test_grounding_check_rejects_unsupported_number() -> None:
    snippets = ["The Pelagic-7 battery pack provides 140 days of continuous endurance."]
    answer = "The Pelagic-7 battery pack provides 365 days of endurance."

    ok, reason = tools.check_answer_grounding(answer, snippets, enabled=True)
    assert ok is False
    assert "365" in reason


def test_grounding_check_rejects_unsupported_model_name_and_entity() -> None:
    snippets = ["Pelagic-7 glider weighs 64 kg and its recovery beacon pings at 12.0 kHz."]
    answer = "The Pelagic-8 glider operates with an acoustic modem baud rate of 12.0 kHz."

    ok, reason = tools.check_answer_grounding(answer, snippets, enabled=True)
    assert ok is False
    assert "Pelagic-8" in reason


def test_grounding_check_can_be_disabled_via_env(monkeypatch: pytest.MonkeyPatch) -> None:
    snippets = ["The Pelagic-7 battery pack provides 140 days of endurance."]
    answer = "The Pelagic-8 glider provides 365 days of endurance."

    monkeypatch.setenv("RAG_GROUNDING_CHECK", "false")
    ok, reason = tools.check_answer_grounding(answer, snippets)
    assert ok is True
    assert reason == "disabled"


def test_agent_loop_replaces_ungrounded_answer_and_logs(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.setattr(
        agent,
        "search_documents",
        lambda q: "Content: Pelagic-7 weighs 64 kg.\n(Source: pelagic.pdf, Page 1)",
    )
    responses = [
        {
            "message": {
                "role": "assistant",
                "tool_calls": [
                    {
                        "function": {
                            "name": "search_documents",
                            "arguments": {"query": "Pelagic-8 weight"},
                        }
                    }
                ],
            }
        },
        {
            "message": {
                "role": "assistant",
                "content": "The Pelagic-8 glider weighs 64 kg.",
            }
        },
    ]
    monkeypatch.setattr(agent.ollama, "chat", lambda **kwargs: responses.pop(0))

    with caplog.at_level(logging.WARNING):
        answer = agent.run_agent("What does Pelagic-8 weigh?")

    assert answer == "I could not find this in the uploaded documents."
    assert "Sources:" not in answer
    assert any("Pelagic-8" in rec.message for rec in caplog.records)


def test_retrieve_documents_caps_chunk_length(monkeypatch: pytest.MonkeyPatch) -> None:
    client = chromadb.EphemeralClient()
    col_name = f"test_cap_{uuid.uuid4().hex[:8]}"
    col = client.create_collection(name=col_name, embedding_function=FakeEmbeddingFunction())
    long_doc = "aurora " + ("x" * 900)
    col.add(documents=[long_doc], metadatas=[{"source": "doc.pdf", "page": 1}], ids=["c1"])

    monkeypatch.setattr(tools, "MAX_CHUNK_CHARS", 120)
    try:
        items = tools.retrieve_documents(col, "aurora", n_results=1, max_distance=None)
    finally:
        client.delete_collection(name=col_name)

    assert len(items) == 1
    assert len(items[0]["snippet"]) == 120
