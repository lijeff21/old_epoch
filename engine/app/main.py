from __future__ import annotations

from collections.abc import Iterator

from fastapi import FastAPI
from fastapi import Depends
from fastapi import File
from fastapi import Query
from fastapi import UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from .config import get_settings
from .graph import GraphDeps, iter_guidance_events
from .langfuse_client import maybe_init_langfuse
from .schemas import AlsIngestOut, AudioAnalysisOut, GuidanceEvent, MemoryIngestIn, MemoryItemOut, SongIdeaIn
from .sse import encode_sse
from .db import SqliteStore
from .embeddings import embed_text
from .audio_analysis import analyze_audio_rhythm
import hashlib
from .als import parse_als
from .auth import require_artist


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title="Epoch Engine", version="0.1.0")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    langfuse = maybe_init_langfuse(settings)
    store = SqliteStore(db_path=settings.db_path)
    store.init()
    deps = GraphDeps(
        openai_api_key=settings.openai_api_key,
        openai_model=settings.openai_model,
        langfuse=langfuse,
        youtube_api_key=settings.youtube_api_key,
        google_cse_api_key=settings.google_cse_api_key,
        google_cse_cx=settings.google_cse_cx,
        store=store,
        allowed_audio_root=settings.allowed_audio_root,
    )

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/v1/memory/ingest", dependencies=[Depends(require_artist)])
    def ingest_memory(payload: MemoryIngestIn) -> dict[str, str]:
        """Store a user memory chunk for future retrieval/ranking."""

        emb = embed_text(deps, payload.text)
        vec = emb[0] if emb else None
        norm = emb[1] if emb else None
        stable_id = hashlib.sha256(payload.text.encode("utf-8")).hexdigest()[:24]
        doc_id = f"mem:{payload.kind}:{stable_id}"
        deps.store.upsert_document(
            doc_id=doc_id,
            kind=str(payload.kind),
            text=payload.text,
            metadata=payload.metadata,
            embedding=vec,
            embedding_norm=norm,
        )
        return {"id": doc_id}

    @app.get("/v1/memory/recent", response_model=list[MemoryItemOut], dependencies=[Depends(require_artist)])
    def list_recent_memory(kind: str | None = Query(default=None), limit: int = Query(default=50, ge=1, le=200)):
        rows = deps.store.list_recent(kind=kind, limit=limit)
        return [
            MemoryItemOut(
                id=r["id"],
                kind=r["kind"],
                text=r["text"],
                metadata=r["metadata"],
                created_at=r["created_at"],
            )
            for r in rows
        ]

    @app.get("/v1/audio/analyze", response_model=AudioAnalysisOut, dependencies=[Depends(require_artist)])
    def analyze_audio(audio_path: str):
        result = analyze_audio_rhythm(deps, audio_path, allowed_root=settings.allowed_audio_root)
        return AudioAnalysisOut(**result)

    @app.post("/v1/guidance/stream", dependencies=[Depends(require_artist)])
    def stream_guidance(idea: SongIdeaIn) -> StreamingResponse:
        def gen() -> Iterator[str]:
            try:
                for event in iter_guidance_events(deps, idea):
                    yield encode_sse(event)
            except Exception as exc:
                yield encode_sse(GuidanceEvent(type="error", message=str(exc)))

        return StreamingResponse(gen(), media_type="text/event-stream")

    @app.post("/v1/als/ingest", response_model=AlsIngestOut, dependencies=[Depends(require_artist)])
    async def ingest_als(file: UploadFile = File(...)):
        """Ingest an Ableton `.als` into a compact graph for analysis + RAG.

        Notes:
        - `.als` files are typically gzip-compressed XML.
        - We do best-effort extraction; schema can vary by Live version.
        """

        filename = file.filename or "unknown.als"
        if not filename.lower().endswith(".als"):
            # Still allow it (some exports lose extension), but tag it.
            pass

        result = parse_als(file.file)
        doc_id = f"als:{result.file_sha256[:24]}"

        emb = embed_text(deps, result.summary_text)
        vec = emb[0] if emb else None
        norm = emb[1] if emb else None

        deps.store.upsert_document(
            doc_id=doc_id,
            kind="als_song_graph",
            text=result.summary_text,
            metadata={
                "filename": filename,
                "file_sha256": result.file_sha256,
                "song_graph": result.song_graph,
            },
            embedding=vec,
            embedding_norm=norm,
        )

        return AlsIngestOut(
            id=doc_id,
            file_sha256=result.file_sha256,
            summary_text=result.summary_text,
            song_graph=result.song_graph,
        )

    return app


app = create_app()

