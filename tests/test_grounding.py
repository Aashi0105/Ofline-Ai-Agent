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


def test_grounding_check_allows_trailing_punctuation_and_time_formats() -> None:
    snippets = [
        "Public educational tours are strictly limited to 18 visitors per group and "
        "run exclusively on Saturday afternoons between 13:00 and 16:30. "
        "Opens at 9:00 and closes at 17:00."
    ]
    answer = "Tours allow 18 visitors on Saturday between 13:00 and 16:30, starting at 09:00."
    ok, reason = tools.check_answer_grounding(answer, snippets, enabled=True)
    assert ok is True, reason


@pytest.mark.parametrize(
    "snippet,answer",
    [
        ("Mount Veridian sits at (3,420) meters elevation.", "It sits at 3420 meters elevation."),
        ("Voltage bus: 800 volts; reserve [72] hours.", "It uses 800 volts and 72 hours reserve."),
        ('Max pressure: "110" bar, freq: 12.0 kHz.', "Tested at 110 bar with a 12.0kHz beacon."),
        ("LED emits at 650 NM wavelength.", "Carry a 650nm LED headlamp."),
        ("Mirror diameter is 2.4 m.", "Mirror diameter is 2.4m."),
    ],
)
def test_grounding_check_normalizes_punctuation_commas_units_and_case(
    snippet: str, answer: str
) -> None:
    ok, reason = tools.check_answer_grounding(answer, [snippet], enabled=True)
    assert ok is True, reason


@pytest.mark.parametrize(
    "snippet,answer,expected_fragment",
    [
        (
            "Calibration dark frames must be acquired with a 900-second exposure.",
            "Exposure time is 1.5 minutes.",
            "1.5",
        ),
        (
            "Primary mirror diameter is 2.4 meters.",
            "Primary mirror diameter is 2.45 meters.",
            "2.45",
        ),
        (
            "Acoustic beacon frequency is 2.45 kHz.",
            "Frequency is 2.4 kHz.",
            "2.4",
        ),
        (
            "Battery lasts 300 days.",
            "Battery lasts 30 days.",
            "30",
        ),
        (
            "Pelagic-7 underwater glider weighs 64 kg.",
            "The Pelagic-8 glider weighs 64 kg.",
            "Pelagic-8",
        ),
    ],
)
def test_grounding_check_negative_cases_still_rejected(
    snippet: str, answer: str, expected_fragment: str
) -> None:
    ok, reason = tools.check_answer_grounding(answer, [snippet], enabled=True)
    assert ok is False
    assert expected_fragment in reason


def test_agent_loop_logs_rejected_draft_and_unsupported_token(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    # Tool result contains Pelagic-7 only (without mentioning Pelagic-8 in question)
    # so the draft answer containing an unsupported number reaches grounding check.
    monkeypatch.setattr(
        agent,
        "search_documents",
        lambda q: "Content: Pelagic-7 battery pack provides 140 days endurance.\n(Source: pelagic.pdf, Page 3)",
    )
    responses = [
        {
            "message": {
                "role": "assistant",
                "tool_calls": [
                    {
                        "function": {
                            "name": "search_documents",
                            "arguments": {"query": "battery pack endurance"},
                        }
                    }
                ],
            }
        },
        {
            "message": {
                "role": "assistant",
                "content": "The battery lasts 999 days.",
            }
        },
    ]
    monkeypatch.setattr(agent.ollama, "chat", lambda **kwargs: responses.pop(0))

    with caplog.at_level(logging.WARNING):
        answer = agent.run_agent("How long does the battery last?")

    assert answer == "I could not find this in the uploaded documents."
    log_text = "\n".join(rec.message for rec in caplog.records)
    assert "999" in log_text
    assert "The battery lasts 999 days." in log_text
