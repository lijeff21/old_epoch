from __future__ import annotations

from pydantic import BaseModel, Field


class Perk(BaseModel):
    title: str
    description: str


class CampaignCreateIn(BaseModel):
    artist_id: str = Field(..., description="Internal or external artist identifier")
    title: str
    description: str
    goal_cents: int
    currency: str = "USD"
    perks: list[Perk] = []


class CampaignOut(BaseModel):
    id: str
    artist_id: str
    title: str
    description: str
    goal_cents: int
    currency: str
    status: str
    perks: list[Perk]
    created_at: str

