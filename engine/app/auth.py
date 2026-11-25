from __future__ import annotations

import hashlib
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

from fastapi import Header, HTTPException


def require_artist(authorization: str | None = Header(default=None)) -> None:
    if not authorization or not authorization.startswith("Bearer ") or not authorization[7:]:
        raise HTTPException(status_code=401, detail="Bearer token required", headers={"WWW-Authenticate": "Bearer"})

    db_path = Path(os.getenv(
        "EPOCH_MARKET_DB_PATH",
        str(Path(__file__).resolve().parents[2] / "market" / "data" / "market.db"),
    )).resolve()
    try:
        with sqlite3.connect(f"file:{quote(str(db_path))}?mode=ro", uri=True) as conn:
            row = conn.execute(
                """SELECT u.role FROM exchange_sessions s
                   JOIN exchange_users u ON u.id = s.user_id
                   WHERE s.token_hash = ? AND s.expires_at > ?""",
                (hashlib.sha256(authorization[7:].encode()).hexdigest(), datetime.now(timezone.utc).isoformat()),
            ).fetchone()
    except sqlite3.Error as exc:
        raise HTTPException(status_code=503, detail="Account service unavailable") from exc

    if row is None:
        raise HTTPException(status_code=401, detail="Invalid or expired token", headers={"WWW-Authenticate": "Bearer"})
    if row[0] != "artist":
        raise HTTPException(status_code=403, detail="Studio requires an artist account")
