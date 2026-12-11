import uuid

import chromadb
import pytest

import agent
from tests.conftest import FakeEmbeddingFunction


def test_agent_loop_with_mocked_ollama_tool_call_then_final_answer(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Verify agent.run_agent executes a tool call and appends a deterministic Sources line."""
    client = chromadb.EphemeralClient()
    col_name = f"test_agent_loop_{uuid.uuid4().hex[:8]}"
    col = client.create_collection(
        name=col_name,
        embedding_function=FakeEmbeddingFunction(),
    )
    col.add(
        documents=["Aurora Ridge mirror uses protected silver coating."],
        metadatas=[{"source": "aurora.pdf", "page": 1}],
        ids=["a1"],
    )
    monkeypatch.setattr(agent, "collection", col)

    recorded_calls: list[list[dict]] = []
    # Note: mocked LLM response deliberately omits citations; code must append Sources line.
    responses = [
        {
            "message": {
                "role": "assistant",
                "tool_calls": [
                    {
                        "function": {
                            "name": "search_documents",
                            "arguments": {
                                "query": "Aurora Ridge mirror uses protected silver coating"
                            },
                        }
                    }
                ],
            }
        },
        {
            "message": {
                "role": "assistant",
                "content": "The mirror uses a protected silver coating.",
            }
        },
    ]

    def fake_chat(*, model, messages, tools, **kwargs):
        assert model == "llama3.2:3b"
        assert tools == agent.tools_schema
        assert "keep_alive" in kwargs
        assert kwargs.get("options", {}).get("num_predict") == agent.MAX_TOKENS
        recorded_calls.append([dict(m) for m in messages])
        return responses.pop(0)

    monkeypatch.setattr(agent.ollama, "chat", fake_chat)

    try:
        answer = agent.run_agent("What coating is on the Aurora Ridge mirror?")
    finally:
        client.delete_collection(name=col_name)

    assert len(recorded_calls) == 2
    second_call_msgs = recorded_calls[1]
    tool_msgs = [m for m in second_call_msgs if m.get("role") == "tool"]
    assert len(tool_msgs) == 1
    assert tool_msgs[0]["name"] == "search_documents"
    assert "protected silver coating" in tool_msgs[0]["content"]
    assert "(Source: aurora.pdf, Page 1)" in tool_msgs[0]["content"]

    assert answer.endswith("Sources: aurora.pdf (Page 1)")
    captured = capsys.readouterr().out
    assert "protected silver coating" in captured
    assert "Sources: aurora.pdf (Page 1)" in captured


def test_agent_loop_preserves_unique_sources_in_relevance_order(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        agent,
        "search_documents",
        lambda q: (
            "Content: Chunk one.\n(Source: doc_b.pdf, Page 3)\n\n"
            "Content: Chunk two.\n(Source: doc_a.pdf, Page 1)\n\n"
            "Content: Chunk three.\n(Source: doc_b.pdf, Page 3)"
        ),
    )

    responses = [
        {
            "message": {
                "role": "assistant",
                "tool_calls": [
                    {
                        "function": {
                            "name": "search_documents",
                            "arguments": {"query": "test query"},
                        }
                    }
                ],
            }
        },
        {
            "message": {
                "role": "assistant",
                "content": "Synthesized answer.",
            }
        },
    ]
    monkeypatch.setattr(agent.ollama, "chat", lambda **kwargs: responses.pop(0))

    answer = agent.run_agent("Tell me about the docs")
    assert answer == "Synthesized answer.\n\nSources: doc_b.pdf (Page 3), doc_a.pdf (Page 1)"


def test_agent_loop_empty_retrieval_returns_refusal_without_second_llm_call(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """When search_documents finds nothing above threshold, return refusal immediately."""
    client = chromadb.EphemeralClient()
    col_name = f"test_agent_empty_{uuid.uuid4().hex[:8]}"
    col = client.create_collection(
        name=col_name,
        embedding_function=FakeEmbeddingFunction(),
    )
    col.add(
        documents=["Aurora Ridge mirror uses protected silver coating."],
        metadatas=[{"source": "aurora.pdf", "page": 1}],
        ids=["a1"],
    )
    monkeypatch.setattr(agent, "collection", col)

    chat_call_count = 0

    def fake_chat(*, model, messages, tools, **kwargs):
        nonlocal chat_call_count
        chat_call_count += 1
        if chat_call_count == 1:
            return {
                "message": {
                    "role": "assistant",
                    "tool_calls": [
                        {
                            "function": {
                                "name": "search_documents",
                                "arguments": {"query": "quantum submarine warp drive"},
                            }
                        }
                    ],
                }
            }
        raise AssertionError("Model must not be called again after empty retrieval")

    monkeypatch.setattr(agent.ollama, "chat", fake_chat)

    try:
        answer = agent.run_agent("What is the warp drive rating?")
    finally:
        client.delete_collection(name=col_name)

    assert chat_call_count == 1
    assert answer == "I could not find this in the uploaded documents."
    assert "I could not find this in the uploaded documents." in capsys.readouterr().out


def test_agent_loop_with_mocked_calculator_tool(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    recorded_calls: list[list[dict]] = []
    responses = [
        {
            "message": {
                "role": "assistant",
                "tool_calls": [
                    {
                        "function": {
                            "name": "safe_calculator",
                            "arguments": {"expression": "12 * 7"},
                        }
                    }
                ],
            }
        },
        {
            "message": {
                "role": "assistant",
                "content": "12 multiplied by 7 equals 84.",
            }
        },
    ]

    def fake_chat(*, model, messages, tools, **kwargs):
        recorded_calls.append([dict(m) for m in messages])
        return responses.pop(0)

    monkeypatch.setattr(agent.ollama, "chat", fake_chat)
    answer = agent.run_agent("What is 12 * 7?")

    assert len(recorded_calls) == 2
    tool_msgs = [m for m in recorded_calls[1] if m.get("role") == "tool"]
    assert len(tool_msgs) == 1
    assert tool_msgs[0]["name"] == "safe_calculator"
    assert tool_msgs[0]["content"] == "84"
    assert "Sources:" not in answer
    assert "84" in capsys.readouterr().out


def test_agent_loop_default_options_omit_temperature_and_seed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """When RAG_TEMPERATURE and RAG_SEED are unset, Ollama defaults are preserved."""
    monkeypatch.delenv("RAG_TEMPERATURE", raising=False)
    monkeypatch.delenv("RAG_SEED", raising=False)

    captured_options: list[dict] = []

    def fake_chat(*, model, messages, tools, **kwargs):
        captured_options.append(dict(kwargs.get("options", {})))
        return {
            "message": {
                "role": "assistant",
                "content": "Hello!",
            }
        }

    monkeypatch.setattr(agent.ollama, "chat", fake_chat)
    answer = agent.run_agent("Hi")

    assert answer == "Hello!"
    assert captured_options == [{"num_predict": agent.MAX_TOKENS}]


def test_agent_loop_passes_temperature_and_seed_only_when_set(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """When RAG_TEMPERATURE and/or RAG_SEED are set, pass them in Ollama chat options."""
    monkeypatch.setenv("RAG_TEMPERATURE", "0")
    monkeypatch.setenv("RAG_SEED", "42")

    captured_options: list[dict] = []

    def fake_chat(*, model, messages, tools, **kwargs):
        captured_options.append(dict(kwargs.get("options", {})))
        return {
            "message": {
                "role": "assistant",
                "content": "Deterministic reply.",
            }
        }

    monkeypatch.setattr(agent.ollama, "chat", fake_chat)
    agent.run_agent("Hi again")
    assert captured_options[-1] == {
        "num_predict": agent.MAX_TOKENS,
        "temperature": 0.0,
        "seed": 42,
    }

    # Setting only RAG_TEMPERATURE should omit seed
    monkeypatch.setenv("RAG_TEMPERATURE", "0.2")
    monkeypatch.delenv("RAG_SEED", raising=False)
    agent.run_agent("Only temp")
    assert captured_options[-1] == {
        "num_predict": agent.MAX_TOKENS,
        "temperature": 0.2,
    }

    # Setting only RAG_SEED should omit temperature
    monkeypatch.delenv("RAG_TEMPERATURE", raising=False)
    monkeypatch.setenv("RAG_SEED", "7")
    agent.run_agent("Only seed")
    assert captured_options[-1] == {
        "num_predict": agent.MAX_TOKENS,
        "seed": 7,
    }
