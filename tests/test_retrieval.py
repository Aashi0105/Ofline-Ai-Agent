from pathlib import Path
import uuid
import chromadb
import pytest

import agent
import ingest
import tools
from tests.conftest import FakeEmbeddingFunction, create_pdf


@pytest.fixture()
def fake_collection(monkeypatch: pytest.MonkeyPatch):
    client = chromadb.EphemeralClient()
    col_name = f"test_fake_retrieval_{uuid.uuid4().hex[:8]}"
    collection = client.create_collection(
        name=col_name,
        embedding_function=FakeEmbeddingFunction(),
    )
    monkeypatch.setattr(agent, "collection", collection)
    yield collection
    client.delete_collection(name=col_name)


def test_search_documents_returns_filename_and_page_citation(
    tmp_path: Path, fake_collection
) -> None:
    pdf_path = create_pdf(
        tmp_path / "handbook.pdf",
        [
            "Mount Veridian optical observatory uses a silver coated mirror.",
            "KelpWare tidal turbines connect to an 800 volt DC battery bank.",
            "Pelagic glider acoustic beacon pings at twelve kilohertz.",
        ],
    )
    ingest.ingest_pdf(str(pdf_path), fake_collection)

    result = agent.search_documents("Pelagic glider acoustic beacon kilohertz")

    assert "Pelagic glider acoustic beacon" in result
    assert "(Source: handbook.pdf, Page 3)" in result


def test_search_documents_configurable_n_results(fake_collection) -> None:
    fake_collection.add(
        documents=[
            "tidal turbine battery voltage inverter",
            "tidal turbine mooring shackle inspection",
            "tidal turbine zinc corrosion anode",
            "tidal turbine subsea cable frequency",
            "tidal turbine desalination water pump",
        ],
        metadatas=[
            {"source": "a.pdf", "page": 1},
            {"source": "a.pdf", "page": 2},
            {"source": "a.pdf", "page": 3},
            {"source": "a.pdf", "page": 4},
            {"source": "a.pdf", "page": 5},
        ],
        ids=["c1", "c2", "c3", "c4", "c5"],
    )

    default_res = agent.search_documents("tidal turbine", max_distance=None)
    assert tools.DEFAULT_N_RESULTS == 4
    assert default_res.count("(Source: a.pdf, Page ") == 4

    custom_res = agent.search_documents("tidal turbine", n_results=2, max_distance=None)
    assert custom_res.count("(Source: a.pdf, Page ") == 2


def test_search_documents_drops_chunks_above_distance_threshold(fake_collection) -> None:
    fake_collection.add(
        documents=[
            "aurora observatory silver mirror elevation",
            "completely unrelated banana pudding recipe",
        ],
        metadatas=[
            {"source": "aurora.pdf", "page": 1},
            {"source": "recipes.pdf", "page": 1},
        ],
        ids=["rel_1", "irr_1"],
    )

    result = agent.search_documents("aurora observatory silver mirror")
    assert "aurora.pdf, Page 1" in result
    assert "banana pudding" not in result

    all_irrelevant = agent.search_documents("quantum cryptography lattice")
    assert all_irrelevant == "No relevant documents found."


def test_search_documents_removes_duplicate_and_near_duplicate_chunks(fake_collection) -> None:
    fake_collection.add(
        documents=[
            "KelpWare microgrid battery bank stores 12.5 MWh at 800 volts DC.",
            "KelpWare microgrid battery bank stores 12.5 MWh at 800 volts DC.",
            "KelpWare microgrid battery bank stores 12.5 MWh at 800 volts.",
            "12.5 MWh at 800 volts DC.",
            "KelpWare tidal turbine array generates 4.2 MW in the eastern channel.",
        ],
        metadatas=[
            {"source": "spec.pdf", "page": 1},
            {"source": "spec_copy.pdf", "page": 1},
            {"source": "spec_near.pdf", "page": 1},
            {"source": "spec_tail.pdf", "page": 1},
            {"source": "spec.pdf", "page": 2},
        ],
        ids=["d1", "d2", "d3", "d4", "d5"],
    )

    result = agent.search_documents(
        "KelpWare microgrid battery bank tidal turbine",
        n_results=5,
        max_distance=None,
    )
    assert result.count("12.5 MWh") == 1
    assert result.count("Page 1)") == 1
    assert "(Source: spec.pdf, Page 2)" in result


def test_search_documents_empty_collection(fake_collection) -> None:
    result = agent.search_documents("anything at all")
    assert result == "No relevant documents found."


def test_search_documents_missing_metadata_fallback(fake_collection) -> None:
    fake_collection.add(
        documents=["Sample document without page metadata."],
        metadatas=[{"source": "data/notes.pdf"}],
        ids=["no_page_1"],
    )

    result = agent.search_documents("Sample document", max_distance=None)
    assert "Sample document without page metadata." in result
    assert "(Source: notes.pdf, Page Unknown)" in result


def test_search_documents_handles_query_exception(monkeypatch: pytest.MonkeyPatch) -> None:
    class BrokenCollection:
        def query(self, **kwargs):
            raise RuntimeError("simulated store failure")

    monkeypatch.setattr(agent, "collection", BrokenCollection())
    result = agent.search_documents("test query")
    assert result.startswith("Error searching documents:")


def test_system_prompt_enforces_grounding_and_refusal() -> None:
    assert "I could not find this in the uploaded documents." in tools.SYSTEM_PROMPT
    assert "Sources:" not in tools.SYSTEM_PROMPT
    assert agent.safe_calculator is tools.safe_calculator
    assert agent.inspect_dataset is tools.inspect_dataset
    assert agent.tools_schema is tools.tools_schema


def test_extract_and_format_sources_line_preserves_order_and_deduplicates() -> None:
    obs = (
        "Content: First chunk\n(Source: b.pdf, Page 2)\n\n"
        "Content: Second chunk\n(Source: a.pdf, Page 1)\n\n"
        "Content: Third chunk\n(Source: b.pdf, Page 2)"
    )
    pairs = tools.extract_sources_from_observation(obs)
    assert pairs == [("b.pdf", "2"), ("a.pdf", "1")]
    assert tools.format_sources_line(pairs) == "Sources: b.pdf (Page 2), a.pdf (Page 1)"
    assert tools.extract_sources_from_observation(tools.EMPTY_RETRIEVAL_MESSAGE) == []
