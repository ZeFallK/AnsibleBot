from pathlib import Path

from langchain_core.documents import Document

from rag.config import Settings
from rag.service import RAGService


def make_settings() -> Settings:
    return Settings(
        ollama_base_url="http://localhost:11434",
        llm_model="test-llm",
        embedding_model="test-embedding",
        chroma_path=Path("/tmp/ansiblebot-test-vector"),
        ansible_dir=Path("ansible"),
    )


class FakeRetriever:
    def retrieve(self, question: str) -> list[Document]:
        assert question == "Quelle tache installe nginx ?"
        return [
            Document(
                page_content="- name: Install nginx\n  apt:\n    name: nginx",
                metadata={
                    "source": "playbooks/setup.yml",
                    "task_name": "Install nginx",
                    "line_start": 4,
                    "line_end": 6,
                },
            )
        ]


class FakeChain:
    def invoke(self, payload: dict[str, str]) -> str:
        assert "[Source 1]" in payload["context"]
        assert payload["question"] == "Quelle tache installe nginx ?"
        return "La tache [Source 1] installe nginx."


def test_service_returns_answer_and_sources() -> None:
    service = RAGService(
        make_settings(),
        retriever=FakeRetriever(),
        chain=FakeChain(),
    )

    result = service.ask("Quelle tache installe nginx ?")

    assert result.answer == "La tache [Source 1] installe nginx."
    assert len(result.sources) == 1
    assert result.sources[0].path == "playbooks/setup.yml"
    assert result.sources[0].line_start == 4


def test_service_rejects_empty_questions() -> None:
    service = RAGService(make_settings(), retriever=FakeRetriever(), chain=FakeChain())

    try:
        service.ask("   ")
    except ValueError as exc:
        assert str(exc) == "Question cannot be empty"
    else:
        raise AssertionError("An empty question should be rejected")
