from pathlib import Path
import uuid
import chromadb
import pytest

import ingest
from tests.conftest import FakeEmbeddingFunction, create_pdf


def test_chunk_text_empty_and_short() -> None:
    assert ingest.chunk_text("") == []
    assert ingest.chunk_text("short text") == ["short text"]


def test_chunk_text_size_and_overlap() -> None:
    text = "".join(chr(65 + (i % 26)) for i in range(2500))
    chunks = ingest.chunk_text(text, chunk_size=1000, overlap=200)

    assert len(chunks) == 4  # starts at 0, 800, 1600, 2400
    assert len(chunks[0]) == 1000
    assert len(chunks[1]) == 1000
    assert len(chunks[2]) == 900
    assert len(chunks[3]) == 100
    # Verify exact 200-character overlap between consecutive full chunks
    assert chunks[0][-200:] == chunks[1][:200]
    assert chunks[1][-200:] == chunks[2][:200]


@pytest.mark.parametrize(
    ("chunk_size", "overlap"),
    [(0, 0), (-10, 0), (100, -1), (100, 100), (100, 150)],
)
def test_chunk_text_invalid_params(chunk_size: int, overlap: int) -> None:
    with pytest.raises(ValueError):
        ingest.chunk_text("hello", chunk_size=chunk_size, overlap=overlap)


def test_extract_pdf_chunks_page_to_citation_mapping(tmp_path: Path) -> None:
    long_page_2 = "alpha beta gamma " * 120  # > 1000 chars -> multiple chunks on page 2
    pdf_path = create_pdf(
        tmp_path / "multi.pdf",
        [
            "First page content about observatory mirrors.",
            long_page_2,
            "Third page content about recovery beacons.",
        ],
    )

    chunks, metadatas, ids, num_pages = ingest.extract_pdf_chunks(str(pdf_path))

    assert num_pages == 3
    assert len(chunks) == len(metadatas) == len(ids)
    # Page 1 -> 1 chunk, Page 2 -> multiple chunks, Page 3 -> 1 chunk
    assert metadatas[0] == {"source": str(pdf_path), "page": 1}
    assert metadatas[-1] == {"source": str(pdf_path), "page": 3}

    page2_metas = [m for m in metadatas if m["page"] == 2]
    assert len(page2_metas) >= 2
    assert len(set(ids)) == len(ids)


def test_ingest_multiple_pdfs_no_id_collision(tmp_path: Path) -> None:
    pdf_a = create_pdf(tmp_path / "doc_a.pdf", ["Document A page one text."])
    pdf_b = create_pdf(tmp_path / "doc_b.pdf", ["Document B page one text."])

    client = chromadb.EphemeralClient()
    col_name = f"test_multi_pdf_{uuid.uuid4().hex[:8]}"
    collection = client.create_collection(
        name=col_name,
        embedding_function=FakeEmbeddingFunction(),
    )

    pages_a = ingest.ingest_pdf(str(pdf_a), collection)
    pages_b = ingest.ingest_pdf(str(pdf_b), collection)

    assert pages_a == 1
    assert pages_b == 1
    assert collection.count() == 2

    stored = collection.get()
    stored_pages = {m["page"] for m in stored["metadatas"]}
    stored_sources = {m["source"] for m in stored["metadatas"]}
    assert stored_pages == {1}
    assert stored_sources == {str(pdf_a), str(pdf_b)}
