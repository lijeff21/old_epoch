from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass
class SqliteMarketStore:
    db_path: str

    def _connect(self) -> sqlite3.Connection:
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def init(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS campaigns (
                    id TEXT PRIMARY KEY,
                    artist_id TEXT NOT NULL,
                    title TEXT NOT NULL,
                    description TEXT NOT NULL,
                    goal_cents INTEGER NOT NULL,
                    currency TEXT NOT NULL,
                    status TEXT NOT NULL,
                    perks_json TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT (datetime('now'))
                );
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS pledges (
                    id TEXT PRIMARY KEY,
                    campaign_id TEXT NOT NULL,
                    fan_handle TEXT NOT NULL,
                    amount_cents INTEGER NOT NULL,
                    currency TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT (datetime('now')),
                    FOREIGN KEY (campaign_id) REFERENCES campaigns (id)
                );
                """
            )

    def list_campaigns(self, limit: int = 50) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM campaigns ORDER BY created_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
            out: list[dict[str, Any]] = []
            for r in rows:
                out.append(
                    {
                        **dict(r),
                        "perks": json.loads(r["perks_json"] or "[]"),
                    }
                )
            return out

    def create_campaign(self, *, campaign: dict[str, Any]) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO campaigns (id, artist_id, title, description, goal_cents, currency, status, perks_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    campaign["id"],
                    campaign["artist_id"],
                    campaign["title"],
                    campaign["description"],
                    int(campaign["goal_cents"]),
                    campaign["currency"],
                    campaign["status"],
                    json.dumps(campaign.get("perks") or []),
                ),
            )

