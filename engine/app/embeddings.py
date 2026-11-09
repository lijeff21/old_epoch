from __future__ import annotations

import math
from typing import Any

from openai import OpenAI


def cosine_similarity(a: list[float], a_norm: float, b: list[float], b_norm: float) -> float:
    if not a or not b:
        return -1.0
    denom = (a_norm or 0.0) * (b_norm or 0.0)
    if denom <= 0:
        return -1.0
    dot = 0.0
    for x, y in zip(a, b):
        dot += float(x) * float(y)
    return dot / denom


def embedding_norm(vec: list[float]) -> float:
    return math.sqrt(sum(float(x) * float(x) for x in vec))


def embed_text(deps: Any, text: str) -> tuple[list[float], float] | None:
    if not deps.openai_api_key:
        return None

    client = OpenAI(api_key=deps.openai_api_key)
    resp = client.embeddings.create(
        model="text-embedding-3-small",
        input=text,
    )
    vec = list(resp.data[0].embedding)
    return vec, embedding_norm(vec)


def embed_texts(deps: Any, texts: list[str]) -> list[tuple[list[float], float]] | None:
    if not deps.openai_api_key:
        return None
    if not texts:
        return []

    client = OpenAI(api_key=deps.openai_api_key)
    resp = client.embeddings.create(
        model="text-embedding-3-small",
        input=texts,
    )

    out: list[tuple[list[float], float]] = []
    for row in resp.data:
        vec = list(row.embedding)
        out.append((vec, embedding_norm(vec)))
    return out

