"""Vector retrieval adapter used by the application-level RAG service."""

from __future__ import annotations

from langchain_core.documents import Document

from rag.config import Settings
from rag.vector_store import create_vector_store


class DocumentRetriever:
    """Keep Chroma-specific retrieval details outside the RAG service."""

    def __init__(self, settings: Settings, vectorstore=None) -> None:
        self.vectorstore = (
            vectorstore if vectorstore is not None else create_vector_store(settings)
        )
        self._retriever = self.vectorstore.as_retriever(
            search_type="similarity",
            search_kwargs={"k": settings.retrieval_k},
        )

    def retrieve(self, question: str) -> list[Document]:
        return list(self._retriever.invoke(question))
