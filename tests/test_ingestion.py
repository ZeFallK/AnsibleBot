from pathlib import Path

from rag.ingestion import IngestionService
from rag.loader import SourceFile
from rag.schemas import DocumentChunk


class FakeLoader:
    def load(self) -> list[SourceFile]:
        return [
            SourceFile(
                path=Path("playbook.yml"),
                relative_path="playbook.yml",
                content="- name: Install nginx\n",
            )
        ]


class FakeChunker:
    def chunk(self, source: SourceFile) -> list[DocumentChunk]:
        return [
            DocumentChunk(
                chunk_id="chunk-1",
                content=source.content,
                source=source.relative_path,
                task_name="Install nginx",
                line_start=1,
                line_end=1,
            )
        ]


class FakeIndexer:
    def __init__(self) -> None:
        self.calls: list[tuple[str, int]] = []

    def replace_source(self, source: str, chunks: list[DocumentChunk]) -> int:
        self.calls.append((source, len(chunks)))
        return len(chunks)


def test_ingestion_service_coordinates_pipeline() -> None:
    indexer = FakeIndexer()
    service = IngestionService(
        settings=None,
        loader=FakeLoader(),
        chunker=FakeChunker(),
        indexer=indexer,
    )

    report = service.run()

    assert report.files_seen == 1
    assert report.files_indexed == 1
    assert report.chunks_indexed == 1
    assert indexer.calls == [("playbook.yml", 1)]
