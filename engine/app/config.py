from __future__ import annotations

from functools import lru_cache
from pydantic import BaseModel
import os
from pathlib import Path


class Settings(BaseModel):
    # CORS
    # Back-compat: EPOCH_ENGINE_ORIGIN is treated as a single origin (or a comma-separated list).
    # Prefer EPOCH_ENGINE_ORIGINS for explicit multi-origin configuration.
    origins: list[str] = []

    # OpenAI (BYOK)
    openai_api_key: str | None = os.getenv("OPENAI_API_KEY")
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

    # Langfuse (optional)
    langfuse_public_key: str | None = os.getenv("LANGFUSE_PUBLIC_KEY")
    langfuse_secret_key: str | None = os.getenv("LANGFUSE_SECRET_KEY")
    langfuse_host: str | None = os.getenv("LANGFUSE_HOST")

    # Discovery (placeholders)
    youtube_api_key: str | None = os.getenv("YOUTUBE_API_KEY")
    google_cse_api_key: str | None = os.getenv("GOOGLE_CSE_API_KEY")
    google_cse_cx: str | None = os.getenv("GOOGLE_CSE_CX")

    # Local persistence
    db_path: str = os.getenv(
        "EPOCH_DB_PATH",
        str(Path(__file__).resolve().parents[1] / "data" / "epoch.db"),
    )

    # Local audio allowlist root (security boundary for reading files by path)
    allowed_audio_root: str = os.getenv(
        "EPOCH_ALLOWED_AUDIO_ROOT",
        str(Path.home()),
    )


@lru_cache
def get_settings() -> Settings:
    raw = os.getenv("EPOCH_ENGINE_ORIGINS") or os.getenv("EPOCH_ENGINE_ORIGIN")
    if raw:
        origins = [s.strip() for s in raw.split(",") if s.strip()]
    else:
        # Default to the common local Vite dev origins.
        origins = [
            "http://localhost:5173",
            "http://127.0.0.1:5173",
        ]
    return Settings(origins=origins)

