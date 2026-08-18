"""Application-level RAG service shared by the CLI and the HTTP API."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from langchain_core.documents import Document
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_ollama import ChatOllama

from rag.config import Settings
from rag.retriever import DocumentRetriever
from rag.schemas import Answer, SourceRef


SYSTEM_PROMPT = """Tu es un assistant specialise dans les fichiers Ansible.
Reponds en francais et utilise uniquement le contexte fourni.
Si le contexte ne permet pas de repondre avec certitude, indique-le clairement.
Cite les extraits utilises avec leur identifiant [Source N].
N'invente jamais de fichier, de tache, de parametre ou de valeur.
"""


class RAGService:
    """Retrieve source context and generate a traceable answer."""

    def __init__(self, settings: Settings, retriever=None, chain=None) -> None:
        self.retriever = (
            retriever if retriever is not None else DocumentRetriever(settings)
        )
        self.chain = chain if chain is not None else self._build_chain(settings)

    @staticmethod
    def _build_chain(settings: Settings):
        prompt = ChatPromptTemplate.from_messages(
            [
                ("system", SYSTEM_PROMPT),
                (
                    "human",
                    "Contexte Ansible:\n\n{context}\n\nQuestion:\n{question}",
                ),
            ]
        )
        llm = ChatOllama(
            model=settings.llm_model,
            base_url=settings.ollama_base_url,
            temperature=settings.temperature,
        )
        return prompt | llm | StrOutputParser()

    def ask(self, question: str) -> Answer:
        normalized_question = question.strip()
        if not normalized_question:
            raise ValueError("Question cannot be empty")

        documents = self.retriever.retrieve(normalized_question)
        if not documents:
            return Answer(
                answer="Aucun extrait Ansible pertinent n'a ete trouve.",
                sources=[],
            )

        context, sources = format_documents(documents)
        generated = self.chain.invoke(
            {"context": context, "question": normalized_question}
        )
        answer = _as_text(generated).strip()
        return Answer(answer=answer, sources=sources)


def format_documents(documents: Sequence[Document]) -> tuple[str, list[SourceRef]]:
    """Format retrieved documents and assign stable source labels for the prompt."""

    blocks: list[str] = []
    sources: list[SourceRef] = []
    source_numbers: dict[tuple[str, str | None, int, int], int] = {}

    for document in documents:
        source = _source_ref(document)
        source_key = (
            source.path,
            source.task_name,
            source.line_start,
            source.line_end,
        )
        source_number = source_numbers.get(source_key)
        if source_number is None:
            sources.append(source)
            source_number = len(sources)
            source_numbers[source_key] = source_number

        blocks.append(
            "\n".join(
                [
                    f"[Source {source_number}] {source.path} "
                    f"(lignes {source.line_start}-{source.line_end})",
                    document.page_content,
                ]
            )
        )

    return "\n\n".join(blocks), sources


def _source_ref(document: Document) -> SourceRef:
    metadata: dict[str, Any] = document.metadata or {}
    return SourceRef(
        path=str(metadata.get("source", "unknown")),
        task_name=_optional_text(metadata.get("task_name")),
        line_start=_as_positive_int(metadata.get("line_start", 1)),
        line_end=_as_positive_int(metadata.get("line_end", 1)),
    )


def _optional_text(value: Any) -> str | None:
    if value is None or value == "":
        return None
    return str(value)


def _as_positive_int(value: Any) -> int:
    try:
        return max(1, int(value))
    except (TypeError, ValueError):
        return 1


def _as_text(value: Any) -> str:
    if isinstance(value, str):
        return value
    content = getattr(value, "content", None)
    return content if isinstance(content, str) else str(value)
