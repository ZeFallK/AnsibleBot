"""Shared data contracts between the RAG pipeline and its entrypoints."""

from __future__ import annotations

from langchain_core.documents import Document
from pydantic import BaseModel, Field


class SourceRef(BaseModel):
    """A traceable reference to an indexed Ansible fragment."""

    path: str
    task_name: str | None = None
    line_start: int = Field(ge=1)
    line_end: int = Field(ge=1)


class DocumentChunk(BaseModel):
    """A source-preserving chunk suitable for vector indexing."""

    chunk_id: str
    content: str = Field(min_length=1)
    source: str
    task_name: str | None = None
    line_start: int = Field(ge=1)
    line_end: int = Field(ge=1)
    kind: str = "task"

    @property
    def metadata(self) -> dict[str, str | int]:
        metadata: dict[str, str | int] = {
            "source": self.source,
            "line_start": self.line_start,
            "line_end": self.line_end,
            "kind": self.kind,
        }
        if self.task_name:
            metadata["task_name"] = self.task_name
        return metadata

    def to_document(self) -> Document:
        return Document(page_content=self.content, metadata=self.metadata)

    def to_source_ref(self) -> SourceRef:
        return SourceRef(
            path=self.source,
            task_name=self.task_name,
            line_start=self.line_start,
            line_end=self.line_end,
        )


class Answer(BaseModel):
    """RAG response returned by both the CLI and the HTTP API."""

    answer: str
    sources: list[SourceRef] = Field(default_factory=list)


class IngestionReport(BaseModel):
    """Summary of one ingestion run."""

    files_seen: int = 0
    files_indexed: int = 0
    chunks_indexed: int = 0
    failed_files: list[str] = Field(default_factory=list)
