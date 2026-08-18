"""CLI entrypoint for indexing Ansible sources."""

from __future__ import annotations

import argparse
from pathlib import Path

from rag.config import get_settings
from rag.ingestion import IngestionService


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Index Ansible files in ChromaDB")
    parser.add_argument(
        "--ansible-dir",
        type=Path,
        help="Override the Ansible source directory for this run",
    )
    return parser


def main() -> int:
    args = build_parser().parse_args()
    settings = get_settings()
    if args.ansible_dir:
        source_dir = args.ansible_dir
        if not source_dir.is_absolute():
            source_dir = Path.cwd() / source_dir
        settings = settings.model_copy(update={"ansible_dir": source_dir})

    report = IngestionService(settings).run()
    print(
        f"Files vus: {report.files_seen} | "
        f"fichiers indexes: {report.files_indexed} | "
        f"chunks indexes: {report.chunks_indexed}"
    )
    for failure in report.failed_files:
        print(f"ERREUR: {failure}")
    return 1 if report.failed_files else 0


if __name__ == "__main__":
    raise SystemExit(main())
