import chromadb
from chromadb.config import Settings
from chromadb.utils.embedding_functions import OllamaEmbeddingFunction
from pypdf import PdfReader
import os


def chunk_text(text: str, chunk_size: int = 1000, overlap: int = 200) -> list[str]:
    """Split text into fixed-size character windows with overlap."""
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")
    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap must satisfy 0 <= overlap < chunk_size")
    if not text:
        return []
    step = chunk_size - overlap
    return [text[j : j + chunk_size] for j in range(0, len(text), step)]


def extract_pdf_chunks(
    pdf_path: str, chunk_size: int = 1000, overlap: int = 200
) -> tuple[list[str], list[dict], list[str], int]:
    """Read a PDF and return (chunks, metadatas, ids, num_pages) with 1-indexed page citations."""
    reader = PdfReader(pdf_path)
    source_name = os.path.basename(pdf_path) or pdf_path
    all_chunks: list[str] = []
    all_metadatas: list[dict] = []
    all_ids: list[str] = []

    for i, page in enumerate(reader.pages):
        text = page.extract_text()
        if text:
            chunks = chunk_text(text, chunk_size=chunk_size, overlap=overlap)
            for k, chunk in enumerate(chunks):
                all_chunks.append(chunk)
                all_metadatas.append({"source": pdf_path, "page": i + 1})
                all_ids.append(f"{source_name}_page{i}_chunk{k}")

    return all_chunks, all_metadatas, all_ids, len(reader.pages)


def ingest_pdf(
    pdf_path: str, collection, chunk_size: int = 1000, overlap: int = 200
) -> int:
    """Chunk a PDF and add its chunks with page metadata into a ChromaDB collection."""
    chunks, metadatas, ids, num_pages = extract_pdf_chunks(
        pdf_path, chunk_size=chunk_size, overlap=overlap
    )
    if chunks:
        collection.add(documents=chunks, metadatas=metadatas, ids=ids)
    return num_pages


def main(pdf_path: str = "data/sample.pdf", db_path: str = "./chroma_db") -> None:
    print("Setting up ChromaDB and Ollama Embeddings...")

    # 1. Setup Ollama Embeddings (Runs locally!)
    ollama_ef = OllamaEmbeddingFunction(
        url="http://localhost:11434/api/embeddings",
        model_name="nomic-embed-text",
    )

    # 2. Setup ChromaDB (Saves locally in a folder)
    chroma_client = chromadb.PersistentClient(
        path=db_path,
        settings=Settings(anonymized_telemetry=False),
    )
    collection = chroma_client.get_or_create_collection(
        name="documents",
        embedding_function=ollama_ef,
    )

    # 3. Read the PDF
    if not os.path.exists(pdf_path):
        print("Error: Please put a file named 'sample.pdf' in the data folder!")
        raise SystemExit(1)

    print(f"Reading {pdf_path}...")

    # 4. Chunk and Store with Page Citations
    print("Chunking and embedding (this might take a minute)...")
    num_pages = ingest_pdf(pdf_path, collection)

    print(f"✅ Success! Ingested {num_pages} pages into offline ChromaDB.")


if __name__ == "__main__":
    main()
