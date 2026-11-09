from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .config import Settings


@dataclass
class LangfuseHandle:
    client: Any


def maybe_init_langfuse(settings: Settings) -> LangfuseHandle | None:
    if not (settings.langfuse_public_key and settings.langfuse_secret_key):
        return None

    try:
        from langfuse import Langfuse

        client = Langfuse(
            public_key=settings.langfuse_public_key,
            secret_key=settings.langfuse_secret_key,
            host=settings.langfuse_host,
        )
        return LangfuseHandle(client=client)
    except Exception:
        # Langfuse is optional; the engine should continue without it.
        return None

