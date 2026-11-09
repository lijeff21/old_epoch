from __future__ import annotations

from functools import lru_cache
from pydantic import BaseModel
import os
from pathlib import Path


class Settings(BaseModel):
    # CORS
    origin: str = os.getenv("EPOCH_ENGINE_ORIGIN", "http://localhost:5173")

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
    return Settings()

