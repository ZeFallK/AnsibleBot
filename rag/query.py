"""Interactive CLI entrypoint for the RAG service."""

from __future__ import annotations

import argparse

from rag.config import get_settings
from rag.schemas import Answer
from rag.service import RAGService


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Ask questions about Ansible sources")
    parser.add_argument("question", nargs="?", help="Ask one question and exit")
    return parser


def print_answer(result: Answer) -> None:
    print(result.answer)
    if not result.sources:
        return

    print("\nSources:")
    for source in result.sources:
        task = f" - {source.task_name}" if source.task_name else ""
        print(f"- {source.path}:{source.line_start}-{source.line_end}{task}")


def main() -> int:
    args = build_parser().parse_args()
    service = RAGService(get_settings())

    if args.question:
        print_answer(service.ask(args.question))
        return 0

    print("AnsibleBot (Ctrl-D ou 'exit' pour quitter)")
    while True:
        try:
            question = input("\nQuestion> ").strip()
        except EOFError:
            print()
            break
        if question.lower() in {"exit", "quit"}:
            break
        if not question:
            continue
        print_answer(service.ask(question))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
