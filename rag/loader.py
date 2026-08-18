"""Load Ansible source files while retaining their original text."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


SUPPORTED_SUFFIXES = {".yml", ".yaml", ".ini"}


@dataclass(frozen=True)
class SourceFile:
    """An Ansible file and the path used to identify it in metadata."""

    path: Path
    relative_path: str
    content: str

    @property
    def suffix(self) -> str:
        return self.path.suffix.lower()


class AnsibleLoader:
    """Recursively load supported files from the configured Ansible root."""

    def __init__(self, root: Path) -> None:
        self.root = root.resolve()

    def load(self) -> list[SourceFile]:
        if not self.root.exists():
            raise FileNotFoundError(f"Ansible directory does not exist: {self.root}")
        if not self.root.is_dir():
            raise NotADirectoryError(f"Ansible path is not a directory: {self.root}")

        files: list[SourceFile] = []
        for path in sorted(self.root.rglob("*")):
            if not path.is_file() or path.suffix.lower() not in SUPPORTED_SUFFIXES:
                continue

            content = path.read_text(encoding="utf-8")
            if not content.strip():
                continue

            files.append(
                SourceFile(
                    path=path,
                    relative_path=path.relative_to(self.root).as_posix(),
                    content=content,
                )
            )

        return files
