"""Factories for the shared Ollama embeddings and Chroma store."""

from __future__ import annotations

from langchain_chroma import Chroma
from langchain_ollama import OllamaEmbeddings

from rag.config import Settings


def create_embeddings(settings: Settings) -> OllamaEmbeddings:
    return OllamaEmbeddings(
        model=settings.embedding_model,
        base_url=settings.ollama_base_url,
    )


def create_vector_store(settings: Settings, embeddings=None) -> Chroma:
    settings.chroma_root.mkdir(parents=True, exist_ok=True)
    return Chroma(
        collection_name=settings.chroma_collection,
        persist_directory=str(settings.chroma_root),
        embedding_function=(
            embeddings if embeddings is not None else create_embeddings(settings)
        ),
    )
