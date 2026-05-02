from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Chunk:
    index: int
    content: str


def chunk_text(text: str, *, chunk_size: int, chunk_overlap: int) -> list[Chunk]:
    cleaned = " ".join(text.split())
    if not cleaned:
        return []

    if chunk_size <= 0:
        raise ValueError("chunk_size debe ser > 0")
    if chunk_overlap < 0:
        raise ValueError("chunk_overlap debe ser >= 0")
    if chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap debe ser < chunk_size")

    chunks: list[Chunk] = []
    start = 0
    idx = 0
    while start < len(cleaned):
        end = min(start + chunk_size, len(cleaned))
        piece = cleaned[start:end].strip()
        if piece:
            chunks.append(Chunk(index=idx, content=piece))
            idx += 1
        if end == len(cleaned):
            break
        start = end - chunk_overlap
    return chunks
