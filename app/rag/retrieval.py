from __future__ import annotations

from dataclasses import dataclass

from rag.db import get_conn
from rag.embeddings import embed_text, to_pgvector_literal


@dataclass(frozen=True)
class RetrievedChunk:
    chunk_id: int
    document_id: int
    file_name: str
    content: str
    score: float  # menor = más similar (distancia coseno)


async def retrieve(question: str, *, top_k: int) -> list[RetrievedChunk]:
    q_emb = await embed_text(question)
    q_lit = to_pgvector_literal(q_emb)

    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT
              c.id,
              c.document_id,
              (c.metadata->>'file_name') as file_name,
              c.content,
              (c.embedding <=> %s::vector) as score
            FROM chunks c
            ORDER BY c.embedding <=> %s::vector
            LIMIT %s
            """,
            (q_lit, q_lit, top_k),
        ).fetchall()

    out: list[RetrievedChunk] = []
    for r in rows:
        out.append(
            RetrievedChunk(
                chunk_id=int(r[0]),
                document_id=int(r[1]),
                file_name=str(r[2] or ""),
                content=str(r[3]),
                score=float(r[4]),
            )
        )
    return out
