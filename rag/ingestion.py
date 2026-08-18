"""Application service coordinating source loading, chunking and indexing."""

from __future__ import annotations

from rag.chunker import AnsibleChunker
from rag.config import Settings
from rag.indexer import ChromaIndexer
from rag.loader import AnsibleLoader
from rag.schemas import IngestionReport


class IngestionService:
    """Run an ingestion pass without coupling it to a CLI or HTTP framework."""

    def __init__(self, settings: Settings, loader=None, chunker=None, indexer=None) -> None:
        self.loader = loader or AnsibleLoader(settings.ansible_root)
        self.chunker = chunker or AnsibleChunker()
        self.indexer = indexer or ChromaIndexer(settings)

    def run(self) -> IngestionReport:
        files = self.loader.load()
        report = IngestionReport(files_seen=len(files))

        for source in files:
            try:
                chunks = self.chunker.chunk(source)
                indexed = self.indexer.replace_source(source.relative_path, chunks)
            except Exception as exc:  # Keep other source files ingestible.
                report.failed_files.append(f"{source.relative_path}: {exc}")
                continue

            report.files_indexed += 1
            report.chunks_indexed += indexed

        return report
