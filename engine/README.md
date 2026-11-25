# Epoch Engine (local)

This directory contains a local-first backend service for Epoch.

It provides:

- A FastAPI HTTP API for Epoch UI clients.
- A LangGraph-managed workflow (orchestrator + workers).
- Server-Sent Events (SSE) streaming so the UI can show fast “Pass A” guidance and later refinements.

## Quickstart

Requires Python 3.11+.

```bash
cd engine
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Optional env vars
export OPENAI_API_KEY="..."          # BYOK
export OPENAI_MODEL="gpt-4o-mini"    # optional
# CORS allowlist for the Studio UI origin (defaults to localhost + 127.0.0.1 on port 5173)
export EPOCH_ENGINE_ORIGINS="http://localhost:5173,http://127.0.0.1:5173"

uvicorn app.main:app --reload --host 127.0.0.1 --port 5040
```

The API will be available at:

- `http://127.0.0.1:5040/health`
- `http://127.0.0.1:5040/v1/guidance/stream` (SSE)
- `http://127.0.0.1:5040/v1/memory/ingest` (store memories)
- `http://127.0.0.1:5040/v1/audio/analyze?audio_path=/abs/path.wav` (rhythm features)
- `http://127.0.0.1:5040/v1/als/ingest` (upload `.als` → extract a song graph)

Studio endpoints under `/v1` require an artist account and a Market bearer token. Start the Market service and use the same `EPOCH_MARKET_DB_PATH` for both services if changing its default. `/health` remains public. This local prototype shares Studio memory between artist accounts; it is not suitable for a multi-user deployment.

## Optional integrations

### Langfuse

Set these env vars to enable tracing:

```bash
export LANGFUSE_PUBLIC_KEY="..."
export LANGFUSE_SECRET_KEY="..."
export LANGFUSE_HOST="https://cloud.langfuse.com"  # or your self-hosted instance
```

### YouTube / Google discovery (placeholders for MVP)

This scaffolding includes config placeholders for:

- YouTube Data API v3
- Google Programmable Search Engine (Custom Search JSON API)

Use official APIs rather than HTML scraping.

## Local RAG store (SQLite)

The engine persists a lightweight local memory store in SQLite (used by `user_rag_worker`).

Set `EPOCH_DB_PATH` to choose where the database lives.

## Audio analysis (rhythm MVP)

If the user provides `audio_path` in the guidance request, the engine will attempt to compute rhythmic features (BPM, onset density, swing proxy) and incorporate them into guidance.

Security boundary:

- The engine only reads audio files under `EPOCH_ALLOWED_AUDIO_ROOT` (defaults to your home directory).
- Extensions allowed: WAV/AIFF/FLAC/OGG.

```bash
export EPOCH_ALLOWED_AUDIO_ROOT="$HOME/Music"
```

## Ableton `.als` ingestion (data only)

Epoch can ingest an Ableton Live Set file (`.als`) as gzip-compressed XML, extract a compact “song graph”, and store it in the local SQLite RAG store. This is meant for analysis agents (vision alignment, inspired-by references, audience fit), not live-control.

