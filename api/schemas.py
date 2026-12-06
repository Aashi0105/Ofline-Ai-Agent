from pydantic import BaseModel, Field


class DocumentSummary(BaseModel):
    id: str
    filename: str
    source: str
    pages: int
    chunks: int


class DocumentUploadResponse(BaseModel):
    id: str
    filename: str
    pages: int
    chunks: int


class DeleteDocumentResponse(BaseModel):
    deleted: str
    chunks_removed: int


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1, description="User question for the agent")


class Citation(BaseModel):
    file: str
    page: int | str
    snippet: str


class ChatResponse(BaseModel):
    answer: str
    citations: list[Citation]
    tools_used: list[str]
    latency_ms: float


class HealthResponse(BaseModel):
    status: str
    offline: bool
    ollama_reachable: bool
    models_available: list[str]
    required_models_ready: bool
    documents_chunks: int
