"""Application configuration loaded from the project environment."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    """Validated runtime settings for ingestion, retrieval and the API."""

    ollama_base_url: str
    llm_model: str
    embedding_model: str
    chroma_path: Path
    ansible_dir: Path

    chroma_collection: str = "ansible_documents"
    retrieval_k: int = Field(default=4, ge=1, le=20)
    temperature: float = Field(default=0.0, ge=0.0, le=2.0)

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @property
    def ansible_root(self) -> Path:
        """Return the Ansible source directory as an absolute path."""

        return self._resolve_path(self.ansible_dir)

    @property
    def chroma_root(self) -> Path:
        """Return the Chroma persistence directory as an absolute path."""

        return self._resolve_path(self.chroma_path)

    @staticmethod
    def _resolve_path(path: Path) -> Path:
        if path.is_absolute():
            return path
        return PROJECT_ROOT / path


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Build settings once and reuse them across CLI/API components."""

    return Settings()
