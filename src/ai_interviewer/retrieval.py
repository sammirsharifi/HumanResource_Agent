"""Small, in-memory semantic retrieval for one interview session."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass

from langchain_openai import OpenAIEmbeddings


@dataclass(frozen=True)
class RetrievedChunk:
    chunk_id: str
    source: str
    text: str
    score: float


@dataclass(frozen=True)
class _StoredChunk:
    chunk_id: str
    source: str
    text: str
    vector: list[float]


def _chunks(text: str, max_chars: int = 850) -> list[str]:
    """Split text into readable chunks while retaining the original wording."""
    words = re.sub(r"\s+", " ", text).strip().split(" ")
    if not words or not words[0]:
        return []

    result: list[str] = []
    current: list[str] = []
    size = 0
    for word in words:
        extra = len(word) + (1 if current else 0)
        if current and size + extra > max_chars:
            result.append(" ".join(current))
            current = []
            size = 0
        current.append(word)
        size += len(word) + (1 if len(current) > 1 else 0)
    if current:
        result.append(" ".join(current))
    return result


def _cosine(left: list[float], right: list[float]) -> float:
    numerator = sum(a * b for a, b in zip(left, right, strict=True))
    left_norm = math.sqrt(sum(value * value for value in left))
    right_norm = math.sqrt(sum(value * value for value in right))
    if not left_norm or not right_norm:
        return 0.0
    return numerator / (left_norm * right_norm)


class SemanticRetriever:
    """Embeds interview documents and returns the nearest text chunks."""

    def __init__(self, embeddings: OpenAIEmbeddings) -> None:
        self._embeddings = embeddings
        self._stored: list[_StoredChunk] = []
        self._next_id: dict[str, int] = {}

    def add_text(self, source: str, text: str) -> None:
        pieces = _chunks(text)
        if not pieces:
            return
        vectors = self._embeddings.embed_documents(pieces)
        next_number = self._next_id.get(source, 1)
        for piece, vector in zip(pieces, vectors, strict=True):
            self._stored.append(
                _StoredChunk(
                    chunk_id=f"{source}-{next_number:03d}",
                    source=source,
                    text=piece,
                    vector=vector,
                )
            )
            next_number += 1
        self._next_id[source] = next_number

    def search(
        self,
        query: str,
        *,
        sources: set[str] | None = None,
        limit: int = 4,
    ) -> list[RetrievedChunk]:
        if not self._stored:
            return []
        query_vector = self._embeddings.embed_query(query)
        candidates = [
            chunk for chunk in self._stored
            if sources is None or chunk.source in sources
        ]
        ranked = sorted(
            (
                RetrievedChunk(
                    chunk_id=chunk.chunk_id,
                    source=chunk.source,
                    text=chunk.text,
                    score=_cosine(query_vector, chunk.vector),
                )
                for chunk in candidates
            ),
            key=lambda item: item.score,
            reverse=True,
        )
        return ranked[:limit]

    def source_text(self, source: str) -> str:
        return "\n".join(chunk.text for chunk in self._stored if chunk.source == source)


def format_retrieval(results: list[RetrievedChunk]) -> str:
    if not results:
        return "No matching evidence was found. Ask the candidate to clarify instead of assuming."
    return "\n\n".join(
        f"[source={item.source}; chunk={item.chunk_id}; similarity={item.score:.3f}]\n"
        f"{item.text}"
        for item in results
    )
