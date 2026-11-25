from __future__ import annotations

from pydantic import BaseModel, Field
from typing import Any
from typing import Literal


Stage = Literal["production", "mixing", "mastering"]


class SongIdeaIn(BaseModel):
    one_liner: str = Field(..., min_length=1, max_length=400)
    stage: Stage = "production"

    vibe_words: list[str] = Field(default_factory=list, max_length=12)
    reference_queries: list[str] = Field(default_factory=list, max_length=6)
    constraints: list[str] = Field(default_factory=list, max_length=12)

    # Optional: local audio file path (e.g. bounced/exported WAV from Ableton).
    # The engine will only read within an allowlisted root and only certain extensions.
    audio_path: str | None = None


class GuidanceItem(BaseModel):
    title: str
    why: str
    ableton_where: str


class GuidanceEvent(BaseModel):
    type: Literal["status", "guidance", "error"]
    message: str | None = None
    pass_name: Literal["immediate", "refined"] | None = None
    items: list[GuidanceItem] | None = None


class MemoryIngestIn(BaseModel):
    kind: str = Field(default="memory", min_length=1, max_length=64)
    text: str = Field(..., min_length=1, max_length=8_000)
    metadata: dict[str, Any] = Field(default_factory=dict)


class MemoryItemOut(BaseModel):
    id: str
    kind: str
    text: str
    metadata: dict[str, Any]
    created_at: int


class AudioAnalysisOut(BaseModel):
    ok: bool
    error: str | None = None

    duration_s: float | None = None
    sr: int | None = None

    bpm: float | None = None
    bpm_confidence: float | None = None
    onset_density_per_s: float | None = None
    swing_ratio_p50: float | None = None
    swing_ratio_p90: float | None = None


class AlsIngestOut(BaseModel):
    id: str
    file_sha256: str
    summary_text: str
    song_graph: dict[str, Any]

