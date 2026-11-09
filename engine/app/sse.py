from __future__ import annotations

import json
from typing import Iterable

from .schemas import GuidanceEvent


def encode_sse(event: GuidanceEvent) -> str:
    payload = json.dumps(event.model_dump(exclude_none=True), ensure_ascii=False)
    # Minimal SSE format: data: <json>\n\n
    return f"data: {payload}\n\n"


def iter_sse(events: Iterable[GuidanceEvent]) -> Iterable[str]:
    for event in events:
        yield encode_sse(event)

