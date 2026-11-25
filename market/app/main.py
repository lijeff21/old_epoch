from __future__ import annotations

import hashlib

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import get_settings
from .db import SqliteMarketStore
from .exchange import create_router, initialize
from .schemas import CampaignCreateIn, CampaignOut


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title="Epoch Market", version="0.1.0")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    store = SqliteMarketStore(db_path=settings.db_path)
    store.init()
    initialize(store)
    app.include_router(create_router(store))

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/v1/campaigns", response_model=list[CampaignOut])
    def list_campaigns():
        rows = store.list_campaigns(limit=50)
        return [CampaignOut(**r) for r in rows]

    @app.post("/v1/campaigns", response_model=CampaignOut)
    def create_campaign(payload: CampaignCreateIn):
        # Stable ID from artist + title (good enough for local MVP)
        stable = hashlib.sha256(f"{payload.artist_id}:{payload.title}".encode("utf-8")).hexdigest()[:24]
        cid = f"camp:{stable}"
        campaign = {
            "id": cid,
            "artist_id": payload.artist_id,
            "title": payload.title,
            "description": payload.description,
            "goal_cents": payload.goal_cents,
            "currency": payload.currency,
            "status": "perks_only",
            "perks": [p.model_dump() for p in payload.perks],
        }
        store.create_campaign(campaign=campaign)
        # Read back via list to include created_at (SQLite default)
        created = next((c for c in store.list_campaigns(limit=10) if c["id"] == cid), None)
        if created is None:
            # Fallback; should not happen.
            created = {**campaign, "perks": campaign.get("perks") or [], "created_at": ""}
        return CampaignOut(**created)

    return app


app = create_app()
