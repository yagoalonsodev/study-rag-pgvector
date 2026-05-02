from __future__ import annotations

import hashlib
import json
from pathlib import Path

from rag.chunking import chunk_text
from rag.config import settings
from rag.db import get_conn
from rag.embeddings import embed_text, to_pgvector_literal
from rag.pdf_extract import extract_text_from_pdf


def sha256_text(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


async def ingest_path(path: Path) -> dict:
    if not path.exists():
        raise FileNotFoundError(str(path))

    pdfs = []
    if path.is_file() and path.suffix.lower() == ".pdf":
        pdfs = [path]
    elif path.is_dir():
        pdfs = sorted([p for p in path.rglob("*.pdf")])
    else:
        raise ValueError("path debe ser un .pdf o un directorio con PDFs")

    ingested_docs = 0
    ingested_chunks = 0
    skipped_docs = 0

    with get_conn() as conn:
        for pdf in pdfs:
            text = extract_text_from_pdf(pdf)
            content_hash = sha256_text(text)

            # Evitar duplicados por contenido
            existing = conn.execute(
                "SELECT id FROM documents WHERE content_sha256 = %s",
                (content_hash,),
            ).fetchone()
            if existing:
                skipped_docs += 1
                continue

            doc_row = conn.execute(
                """
                INSERT INTO documents (source, file_name, content_sha256)
                VALUES (%s, %s, %s)
                RETURNING id
                """,
                ("local", pdf.name, content_hash),
            ).fetchone()
            document_id = int(doc_row[0])
            ingested_docs += 1

            chunks = chunk_text(
                text,
                chunk_size=settings.chunk_size,
                chunk_overlap=settings.chunk_overlap,
            )

            for ch in chunks:
                emb = await embed_text(ch.content)
                emb_lit = to_pgvector_literal(emb)
                conn.execute(
                    """
                    INSERT INTO chunks (document_id, chunk_index, content, embedding, metadata)
                    VALUES (%s, %s, %s, %s::vector, %s::jsonb)
                    """,
                    (
                        document_id,
                        ch.index,
                        ch.content,
                        emb_lit,
                        json.dumps({"file_name": pdf.name}),
                    ),
                )
                ingested_chunks += 1

        # Ayuda a ivfflat
        conn.execute("ANALYZE chunks")

    return {
        "pdfs_found": len(pdfs),
        "docs_ingested": ingested_docs,
        "docs_skipped": skipped_docs,
        "chunks_ingested": ingested_chunks,
    }
