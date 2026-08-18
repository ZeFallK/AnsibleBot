"""FastAPI entrypoint for the shared RAG application service."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any, AsyncIterator

from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field

from rag.config import get_settings
from rag.schemas import Answer
from rag.service import RAGService


class QueryRequest(BaseModel):
    question: str = Field(min_length=1, max_length=4000)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    app.state.rag_service = RAGService(get_settings())
    yield
    app.state.rag_service = None


app = FastAPI(
    title="AnsibleBot API",
    version="0.1.0",
    lifespan=lifespan,
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/query", response_model=Answer)
def query(payload: QueryRequest, request: Request) -> Answer:
    service: Any = getattr(request.app.state, "rag_service", None)
    if service is None:
        raise HTTPException(status_code=503, detail="RAG service is not ready")

    try:
        return service.ask(payload.question)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
