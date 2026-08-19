"""FastAPI app: parameterized ingest + retrieval UI."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

try:
    from dotenv import load_dotenv

    load_dotenv(ROOT / ".env")
except ImportError:
    pass

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from src.config import (
    CHUNK_OVERLAP_MAX,
    CHUNK_OVERLAP_MIN,
    CHUNK_SIZE_MAX,
    CHUNK_SIZE_MIN,
    DEFAULT_CHUNK_METHOD,
    DEFAULT_CHUNK_OVERLAP,
    DEFAULT_CHUNK_SIZE,
    DEFAULT_EMBEDDING_MODEL,
    DEFAULT_K,
    K_MAX,
    K_MIN,
    PipelineParams,
    ui_options,
)
from src.pipeline import RAGPipeline

STATIC_DIR = Path(__file__).resolve().parent / "static"
pipeline = RAGPipeline()
app = FastAPI(title="RAG Retrieval Lab", version="1.0.0")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


class IngestRequest(BaseModel):
    embedding_model: str = DEFAULT_EMBEDDING_MODEL
    chunk_method: str = DEFAULT_CHUNK_METHOD
    chunk_size: int = Field(default=DEFAULT_CHUNK_SIZE, ge=CHUNK_SIZE_MIN, le=CHUNK_SIZE_MAX)
    chunk_overlap: int = Field(
        default=DEFAULT_CHUNK_OVERLAP, ge=CHUNK_OVERLAP_MIN, le=CHUNK_OVERLAP_MAX
    )
    k: int = Field(default=DEFAULT_K, ge=K_MIN, le=K_MAX)


class RetrieveRequest(BaseModel):
    query: str
    k: int = Field(default=DEFAULT_K, ge=K_MIN, le=K_MAX)


def _sse(payload: dict) -> str:
    return f"data: {json.dumps(payload)}\n\n"


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/options")
def options() -> dict:
    return ui_options()


@app.get("/api/status")
def status() -> dict:
    return pipeline.status()


@app.post("/api/ingest")
def ingest(body: IngestRequest) -> StreamingResponse:
    params = PipelineParams(
        embedding_model=body.embedding_model,
        chunk_method=body.chunk_method,
        chunk_size=body.chunk_size,
        chunk_overlap=body.chunk_overlap,
        k=body.k,
    )

    def generate():
        try:
            params.validate()
            for event in pipeline.ingest(params):
                yield _sse(event)
        except Exception as exc:
            yield _sse({"stage": "error", "message": str(exc), "percent": 0})

    return StreamingResponse(generate(), media_type="text/event-stream")


@app.post("/api/retrieve")
def retrieve(body: RetrieveRequest) -> dict:
    try:
        return pipeline.retrieve(body.query, body.k)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
