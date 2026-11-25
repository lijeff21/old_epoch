from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from pydantic import BaseModel


class Settings(BaseModel):
    # CORS allowlist (comma-separated)
    origins: list[str]

    db_path: str


@lru_cache
def get_settings() -> Settings:
    raw = os.getenv("EPOCH_MARKET_ORIGINS")
    if raw:
        origins = [s.strip() for s in raw.split(",") if s.strip()]
    else:
        origins = [
            "http://localhost:5173",
            "http://127.0.0.1:5173",
        ]

    db_path = os.getenv(
        "EPOCH_MARKET_DB_PATH",
        str(Path(__file__).resolve().parents[1] / "data" / "market.db"),
    )
    return Settings(origins=origins, db_path=db_path)

