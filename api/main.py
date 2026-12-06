from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from api import service
from api.schemas import (
    ChatRequest,
    ChatResponse,
    DeleteDocumentResponse,
    DocumentSummary,
    DocumentUploadResponse,
    HealthResponse,
)

app = FastAPI(
    title="Offline AI Agent API",
    description="100% local RAG and tool-calling API powered by Ollama and ChromaDB.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(**service.check_health())


@app.get("/documents", response_model=list[DocumentSummary])
def get_documents() -> list[DocumentSummary]:
    return [DocumentSummary(**doc) for doc in service.list_documents()]


@app.post("/documents", response_model=DocumentUploadResponse, status_code=201)
async def upload_document(file: UploadFile = File(...)) -> DocumentUploadResponse:
    raw = await file.read()
    try:
        result = service.save_and_ingest_pdf(file.filename or "", raw)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail=f"Failed to ingest PDF (ensure Ollama is running with nomic-embed-text): {exc}",
        ) from exc
    return DocumentUploadResponse(**result)


@app.delete("/documents/{doc_id}", response_model=DeleteDocumentResponse)
def delete_document(doc_id: str) -> DeleteDocumentResponse:
    removed = service.delete_document_chunks(doc_id)
    if removed == 0:
        raise HTTPException(status_code=404, detail=f"Document '{doc_id}' not found.")
    return DeleteDocumentResponse(deleted=doc_id, chunks_removed=removed)


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    question = request.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Question must not be empty.")
    try:
        result = service.run_chat(question)
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail=f"Agent execution failed (ensure Ollama is running at http://localhost:11434): {exc}",
        ) from exc
    return ChatResponse(**result)
