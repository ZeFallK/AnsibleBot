"""Index source chunks in a persistent Chroma collection."""

from __future__ import annotations

from collections.abc import Sequence

from rag.config import Settings
from rag.schemas import DocumentChunk
from rag.vector_store import create_vector_store


class ChromaIndexer:
    """Replace all indexed chunks for a source file without deleting first."""

    def __init__(self, settings: Settings, vectorstore=None) -> None:
        self.vectorstore = (
            vectorstore if vectorstore is not None else create_vector_store(settings)
        )

    def replace_source(self, source: str, chunks: Sequence[DocumentChunk]) -> int:
        existing = self.vectorstore.get(where={"source": source})
        existing_ids = set(existing.get("ids", []))

        if not chunks:
            if existing_ids:
                self.vectorstore.delete(ids=list(existing_ids))
            return 0

        documents = [chunk.to_document() for chunk in chunks]
        ids = [chunk.chunk_id for chunk in chunks]
        self.vectorstore.add_documents(documents, ids=ids)
        stale_ids = existing_ids.difference(ids)
        if stale_ids:
            self.vectorstore.delete(ids=list(stale_ids))
        return len(documents)
