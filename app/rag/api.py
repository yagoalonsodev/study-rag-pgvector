from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

from rag.config import settings
from rag.ingest import ingest_path
from rag.llm import chat_with_context
from rag.retrieval import retrieve

app = FastAPI(title="RAG PDFs (pgvector + Ollama)")


class AskRequest(BaseModel):
    question: str = Field(min_length=1)
    top_k: int | None = Field(default=None, ge=1, le=20)


class SourceItem(BaseModel):
    file_name: str
    chunk_id: int
    score: float
    excerpt: str


class AskResponse(BaseModel):
    answer: str
    sources: list[SourceItem]


@app.get("/health")
def health() -> dict[str, Any]:
    return {"ok": True}


@app.post("/ingest")
async def ingest(path: str = Query(..., description="Ej: data/raw")) -> dict[str, Any]:
    try:
        p = Path("/app") / path
        res = await ingest_path(p)
        return {"ok": True, **res}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/ask", response_model=AskResponse)
async def ask(req: AskRequest) -> AskResponse:
    top_k = req.top_k or settings.top_k
    chunks = await retrieve(req.question, top_k=top_k)
    if not chunks:
        return AskResponse(
            answer=(
                "Todavía no hay PDFs ingeridos (o no se han generado chunks). "
                "Copia tus PDFs a `data/raw/` y llama a `POST /ingest?path=data/raw`."
            ),
            sources=[],
        )
    context_blocks = [
        f"[{c.file_name} | chunk_id={c.chunk_id} | score={c.score:.4f}]\n{c.content}"
        for c in chunks
    ]
    answer = await chat_with_context(question=req.question, context_blocks=context_blocks)
    sources = [
        SourceItem(
            file_name=c.file_name,
            chunk_id=c.chunk_id,
            score=c.score,
            excerpt=(c.content[:280] + "…") if len(c.content) > 280 else c.content,
        )
        for c in chunks
    ]
    return AskResponse(answer=answer, sources=sources)
