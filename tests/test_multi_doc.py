import uuid
from pathlib import Path

import chromadb
from fastapi.testclient import TestClient
import pytest

import agent
from api import service
from api.main import app
import tools
from tests.conftest import FakeEmbeddingFunction, create_pdf


@pytest.fixture()
def multi_doc_collection():
    client = chromadb.EphemeralClient()
    col_name = f"test_multi_{uuid.uuid4().hex[:8]}"
    collection = client.create_collection(
        name=col_name,
        embedding_function=FakeEmbeddingFunction(),
    )
    yield collection
    client.delete_collection(name=col_name)


def test_two_pdfs_ingested_together_and_both_searchable(
    tmp_path: Path, multi_doc_collection
) -> None:
    data_dir = tmp_path / "data"
    pdf_a = create_pdf(
        tmp_path / "observatory.pdf",
        ["Mount Veridian optical observatory uses a silver coated mirror."],
    )
    pdf_b = create_pdf(
        tmp_path / "glider.pdf",
        ["Pelagic-7 underwater glider acoustic beacon pings at 12.0 kHz."],
    )

    tools.ingest_pdf_bytes(
        multi_doc_collection, "observatory.pdf", pdf_a.read_bytes(), data_dir=data_dir
    )
    tools.ingest_pdf_bytes(
        multi_doc_collection, "glider.pdf", pdf_b.read_bytes(), data_dir=data_dir
    )

    docs = tools.list_documents(multi_doc_collection)
    assert [d["filename"] for d in docs] == ["glider.pdf", "observatory.pdf"]

    stored = multi_doc_collection.get(include=["metadatas"])
    assert all(set(m.keys()) == {"source", "page"} for m in stored["metadatas"])
    assert {m["source"] for m in stored["metadatas"]} == {
        "observatory.pdf",
        "glider.pdf",
    }

    res_a = tools.search_documents_in_collection(
        multi_doc_collection, "Mount Veridian optical observatory silver mirror"
    )
    assert "(Source: observatory.pdf, Page 1)" in res_a

    res_b = tools.search_documents_in_collection(
        multi_doc_collection, "Pelagic-7 underwater glider acoustic beacon"
    )
    assert "(Source: glider.pdf, Page 1)" in res_b


def test_deleting_one_pdf_leaves_other_intact(
    tmp_path: Path, multi_doc_collection
) -> None:
    data_dir = tmp_path / "data"
    pdf_a = create_pdf(
        tmp_path / "alpha.pdf",
        ["Alpha turbine nominal output is 500 kilowatts."],
    )
    pdf_b = create_pdf(
        tmp_path / "beta.pdf",
        ["Beta battery rack runs at 800 volts DC."],
    )

    tools.ingest_pdf_bytes(
        multi_doc_collection, "alpha.pdf", pdf_a.read_bytes(), data_dir=data_dir
    )
    tools.ingest_pdf_bytes(
        multi_doc_collection, "beta.pdf", pdf_b.read_bytes(), data_dir=data_dir
    )

    removed = tools.delete_document_chunks(
        multi_doc_collection, "alpha.pdf", data_dir=data_dir
    )
    assert removed == 1
    assert not (data_dir / "alpha.pdf").exists()
    assert (data_dir / "beta.pdf").exists()

    docs = tools.list_documents(multi_doc_collection)
    assert [d["filename"] for d in docs] == ["beta.pdf"]

    assert (
        tools.search_documents_in_collection(
            multi_doc_collection, "Alpha turbine nominal output 500 kilowatts"
        )
        == tools.EMPTY_RETRIEVAL_MESSAGE
    )
    beta_res = tools.search_documents_in_collection(
        multi_doc_collection, "Beta battery rack 800 volts DC"
    )
    assert "(Source: beta.pdf, Page 1)" in beta_res


def test_same_name_reupload_replaces_without_duplicates(
    tmp_path: Path, multi_doc_collection
) -> None:
    data_dir = tmp_path / "data"
    other_pdf = create_pdf(
        tmp_path / "other.pdf",
        ["Separate document about harbour dredging permits."],
    )
    v1_pdf = create_pdf(
        tmp_path / "manual.pdf",
        ["Version one describes helium coolant valves."],
    )
    v2_pdf = create_pdf(
        tmp_path / "manual_v2.pdf",
        ["Version two describes titanium ballast tanks."],
    )

    tools.ingest_pdf_bytes(
        multi_doc_collection, "other.pdf", other_pdf.read_bytes(), data_dir=data_dir
    )
    tools.ingest_pdf_bytes(
        multi_doc_collection, "manual.pdf", v1_pdf.read_bytes(), data_dir=data_dir
    )
    tools.ingest_pdf_bytes(
        multi_doc_collection, "manual.pdf", v2_pdf.read_bytes(), data_dir=data_dir
    )

    docs = tools.list_documents(multi_doc_collection)
    assert [d["filename"] for d in docs] == ["manual.pdf", "other.pdf"]
    assert multi_doc_collection.count() == 2

    all_docs_text = "\n".join(multi_doc_collection.get()["documents"])
    assert "helium coolant" not in all_docs_text
    assert "titanium ballast" in all_docs_text
    assert "harbour dredging" in all_docs_text


def test_api_multi_document_replace_and_delete(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, multi_doc_collection
) -> None:
    monkeypatch.setattr(agent, "collection", multi_doc_collection)
    monkeypatch.setattr(service, "DATA_DIR", tmp_path / "data")
    client = TestClient(app)

    pdf1 = create_pdf(tmp_path / "first.pdf", ["First document coral reef survey."])
    pdf2 = create_pdf(tmp_path / "second.pdf", ["Second document wind turbine maintenance."])
    pdf1_v2 = create_pdf(tmp_path / "first_new.pdf", ["First document updated seagrass survey."])

    assert client.post(
        "/documents", files={"file": ("first.pdf", pdf1.read_bytes(), "application/pdf")}
    ).status_code == 201
    assert client.post(
        "/documents", files={"file": ("second.pdf", pdf2.read_bytes(), "application/pdf")}
    ).status_code == 201

    docs = client.get("/documents").json()
    assert [d["id"] for d in docs] == ["first.pdf", "second.pdf"]

    # Re-upload first.pdf -> replaces only first.pdf, leaves second.pdf intact
    assert client.post(
        "/documents", files={"file": ("first.pdf", pdf1_v2.read_bytes(), "application/pdf")}
    ).status_code == 201
    docs_after = client.get("/documents").json()
    assert [d["id"] for d in docs_after] == ["first.pdf", "second.pdf"]
    assert multi_doc_collection.count() == 2

    # Delete first.pdf -> second.pdf stays
    del_res = client.delete("/documents/first.pdf")
    assert del_res.status_code == 200
    assert [d["id"] for d in client.get("/documents").json()] == ["second.pdf"]


def test_build_system_prompt_and_schema_expose_available_files(
    tmp_path: Path, multi_doc_collection
) -> None:
    data_dir = tmp_path / "data"
    uploads_dir = data_dir / "uploads"
    pdf = create_pdf(tmp_path / "guide.pdf", ["Field guide content."])
    tools.ingest_pdf_bytes(
        multi_doc_collection, "guide.pdf", pdf.read_bytes(), data_dir=data_dir
    )
    tools.save_uploaded_csv("metrics.csv", b"col\n1\n", uploads_dir=uploads_dir)

    prompt = tools.build_system_prompt(multi_doc_collection, uploads_dir=uploads_dir)
    assert "guide.pdf (1 pages)" in prompt
    assert "metrics.csv" in prompt
    assert "data/data.csv" not in prompt

    csv_tool = next(
        t["function"] for t in tools.tools_schema if t["function"]["name"] == "inspect_dataset"
    )
    assert "filename" in csv_tool["parameters"]["properties"]
    assert csv_tool["parameters"]["required"] == ["filename"]
