import asyncio
import hashlib
import hmac
import secrets
import sqlite3
import time
import uuid
from contextlib import closing
from datetime import datetime, timedelta, timezone
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field, field_validator

from .db import SqliteMarketStore


class Credentials(BaseModel):
    username: str = Field(min_length=3, max_length=32, pattern=r"^[a-zA-Z0-9_]+$")
    password: str = Field(min_length=10, max_length=128)

    @field_validator("username")
    @classmethod
    def normalize_username(cls, value: str) -> str:
        return value.lower()


class RegisterIn(Credentials):
    role: str = Field(default="fan", pattern=r"^(fan|artist)$")


class SongIn(BaseModel):
    title: str = Field(min_length=1, max_length=100)
    shares: int = Field(default=10000, ge=10000, le=10000)
    price_cents: int = Field(default=10, ge=10, le=10)

    @field_validator("title")
    @classmethod
    def title_not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Title cannot be blank")
        return value


class QuoteIn(BaseModel):
    quantity: int = Field(ge=1, le=10000)
    side: str = Field(pattern=r"^(buy|sell)$")


class TradeIn(QuoteIn):
    expected_price_cents: int = Field(ge=1, le=1000000)
    expected_available_shares: int = Field(ge=0, le=10000)
    expected_total_cents: int = Field(ge=0)


class AmountIn(BaseModel):
    amount_cents: int = Field(ge=1, le=10000000000)


class BorrowIn(AmountIn):
    purpose: str = Field(min_length=10, max_length=500)

    @field_validator("purpose")
    @classmethod
    def purpose_not_blank(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 10:
            raise ValueError("Describe the funding purpose in at least 10 characters")
        return value


def trade_quote(song: sqlite3.Row, payload: QuoteIn) -> dict:
    public_shares = song["total_shares"] // 2
    available = song["available_shares"]
    end = available - payload.quantity if payload.side == "buy" else available + payload.quantity
    if end < 0 or end > public_shares:
        raise HTTPException(status_code=400, detail="Not enough shares available" if end < 0 else "Sale exceeds public share supply")
    denominator = 2 * public_shares
    anchor = song["curve_anchor_cents"]
    anchor_available = song["curve_anchor_available"]
    def price_numerator(shares_available: int) -> int:
        return max(denominator, anchor * (denominator + anchor_available - shares_available))
    lower, upper = sorted((available, end))
    total_numerator = sum(price_numerator(index) + price_numerator(index + 1) for index in range(lower, upper))
    total_denominator = 2 * denominator
    total = ((total_numerator + total_denominator - 1) // total_denominator if payload.side == "buy"
             else total_numerator // total_denominator)
    new_price = (price_numerator(end) + denominator // 2) // denominator
    if new_price > 1000000:
        raise HTTPException(status_code=400, detail="Trade would exceed the $10,000 simulated price cap")
    return {"total_cents": total, "new_price_cents": new_price, "available_shares": available,
            "price_cents": song["price_cents"]}


def funding_estimate(conn: sqlite3.Connection, user_id: str) -> dict:
    song_count = conn.execute("SELECT COUNT(*) FROM exchange_songs WHERE artist_id = ?", (user_id,)).fetchone()[0]
    supporters = conn.execute("""SELECT COUNT(DISTINCT h.user_id) FROM exchange_holdings h
        JOIN exchange_songs s ON s.id = h.song_id
        WHERE s.artist_id = ? AND h.user_id != ? AND h.quantity > 0""", (user_id, user_id)).fetchone()[0]
    backing = conn.execute("""SELECT COALESCE(SUM(h.quantity * s.price_cents), 0)
        FROM exchange_holdings h JOIN exchange_songs s ON s.id = h.song_id
        WHERE s.artist_id = ? AND h.user_id != ? AND h.quantity > 0""", (user_id, user_id)).fetchone()[0]
    activity = conn.execute("""SELECT COALESCE(SUM(t.quantity), 0) FROM exchange_trades t
        JOIN exchange_songs s ON s.id = t.song_id WHERE s.artist_id = ? AND t.user_id != ?
        AND t.created_at >= datetime('now', '-30 days')""", (user_id, user_id)).fetchone()[0]
    components = {"catalog_cents": min(song_count, 20) * 50000,
                  "supporters_cents": min(supporters, 20) * 5000,
                  "backing_cents": min(backing // 2, 250000),
                  "activity_cents": min(activity, 1000) * 10}
    return {**components, "supporters": supporters, "recent_shares_traded": activity,
            "estimate_cents": sum(components.values())}


def password_hash(password: str, salt: Optional[str] = None) -> str:
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 310000).hex()
    return f"{salt}${digest}"


def verify_password(password: str, stored: str) -> bool:
    salt, _ = stored.split("$", 1)
    return hmac.compare_digest(password_hash(password, salt), stored)


def initialize(store: SqliteMarketStore) -> None:
    with store._connect() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS exchange_users (
                id TEXT PRIMARY KEY, username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL, balance_cents INTEGER NOT NULL DEFAULT 100000,
                debt_cents INTEGER NOT NULL DEFAULT 0,
                role TEXT NOT NULL DEFAULT 'fan'
            );
            CREATE TABLE IF NOT EXISTS exchange_sessions (
                token_hash TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES exchange_users(id),
                expires_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS exchange_songs (
                id TEXT PRIMARY KEY, artist_id TEXT NOT NULL REFERENCES exchange_users(id),
                title TEXT NOT NULL, total_shares INTEGER NOT NULL,
                available_shares INTEGER NOT NULL, price_cents INTEGER NOT NULL,
                previous_price_cents INTEGER NOT NULL, created_at TEXT NOT NULL DEFAULT (datetime('now'))
            );
            CREATE TABLE IF NOT EXISTS exchange_holdings (
                user_id TEXT NOT NULL REFERENCES exchange_users(id),
                song_id TEXT NOT NULL REFERENCES exchange_songs(id),
                quantity INTEGER NOT NULL, PRIMARY KEY (user_id, song_id)
            );
            CREATE TABLE IF NOT EXISTS exchange_trades (
                id TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES exchange_users(id),
                song_id TEXT NOT NULL REFERENCES exchange_songs(id), side TEXT NOT NULL,
                quantity INTEGER NOT NULL, price_cents INTEGER NOT NULL,
                new_price_cents INTEGER NOT NULL, created_at TEXT NOT NULL DEFAULT (datetime('now'))
            );
            CREATE TABLE IF NOT EXISTS exchange_history (
                seq INTEGER PRIMARY KEY AUTOINCREMENT, song_id TEXT NOT NULL,
                artist_id TEXT NOT NULL, price_cents INTEGER NOT NULL,
                held_shares INTEGER NOT NULL, recorded_ms INTEGER NOT NULL
            );
            CREATE INDEX IF NOT EXISTS exchange_history_time ON exchange_history(recorded_ms, seq);
            CREATE INDEX IF NOT EXISTS exchange_history_song ON exchange_history(song_id, seq);
            CREATE TABLE IF NOT EXISTS exchange_borrow_requests (
                id TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES exchange_users(id),
                amount_cents INTEGER NOT NULL, fee_cents INTEGER NOT NULL, purpose TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT (datetime('now'))
            );
        """)

        columns = {row["name"] for row in conn.execute("PRAGMA table_info(exchange_users)").fetchall()}
        if "role" not in columns:
            conn.execute("ALTER TABLE exchange_users ADD COLUMN role TEXT NOT NULL DEFAULT 'fan'")
        song_columns = {row["name"] for row in conn.execute("PRAGMA table_info(exchange_songs)").fetchall()}
        if "curve_anchor_cents" not in song_columns:
            conn.execute("ALTER TABLE exchange_songs ADD COLUMN curve_anchor_cents INTEGER")
            conn.execute("ALTER TABLE exchange_songs ADD COLUMN curve_anchor_available INTEGER")
            conn.execute("UPDATE exchange_songs SET curve_anchor_cents = price_cents, curve_anchor_available = available_shares")
        conn.execute("""INSERT INTO exchange_history (song_id, artist_id, price_cents, held_shares, recorded_ms)
                        SELECT s.id, s.artist_id, s.price_cents, COALESCE(SUM(h.quantity), 0), ?
                        FROM exchange_songs s LEFT JOIN exchange_holdings h ON h.song_id = s.id
                        WHERE NOT EXISTS (SELECT 1 FROM exchange_history history WHERE history.song_id = s.id)
                        GROUP BY s.id""", (int(time.time() * 1000),))


def register(conn: sqlite3.Connection, credentials: RegisterIn) -> str:
    user_id = uuid.uuid4().hex
    try:
        conn.execute(
            "INSERT INTO exchange_users (id, username, password_hash, role) VALUES (?, ?, ?, ?)",
            (user_id, credentials.username, password_hash(credentials.password), credentials.role),
        )
    except sqlite3.IntegrityError as exc:
        raise HTTPException(status_code=409, detail="Username already exists") from exc
    return user_id


def create_song(conn: sqlite3.Connection, user_id: str, song: SongIn) -> str:
    song_id = uuid.uuid4().hex
    conn.execute(
        """INSERT INTO exchange_songs
           (id, artist_id, title, total_shares, available_shares, price_cents, previous_price_cents, curve_anchor_cents, curve_anchor_available)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (song_id, user_id, song.title, song.shares, song.shares // 2, song.price_cents, song.price_cents, song.price_cents, song.shares // 2),
    )
    conn.execute("INSERT INTO exchange_history (song_id, artist_id, price_cents, held_shares, recorded_ms) VALUES (?, ?, ?, 0, ?)",
                 (song_id, user_id, song.price_cents, int(time.time() * 1000)))
    return song_id


def create_router(store: SqliteMarketStore) -> APIRouter:
    router = APIRouter(prefix="/v1/exchange", tags=["exchange simulation"])

    @router.get("/events")
    async def events():
        async def stream():
            with closing(store._connect()) as conn:
                cursor = conn.execute("SELECT COALESCE(MAX(seq), 0) FROM exchange_history").fetchone()[0]
            yield "data: refresh\n\n"
            heartbeat = time.monotonic()
            while True:
                await asyncio.sleep(0.5)
                with closing(store._connect()) as conn:
                    latest = conn.execute("SELECT COALESCE(MAX(seq), 0) FROM exchange_history").fetchone()[0]
                if latest != cursor:
                    cursor = latest
                    yield "data: refresh\n\n"
                if time.monotonic() - heartbeat >= 15:
                    heartbeat = time.monotonic()
                    yield ": heartbeat\n\n"

        return StreamingResponse(stream(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

    @router.get("/trends")
    def trends(period: str = "day"):
        durations = {"day": 24, "week": 24 * 7, "month": 24 * 30}
        if period not in durations:
            raise HTTPException(status_code=422, detail="Invalid trend period")
        now = int(time.time() * 1000)
        start = now - durations[period] * 60 * 60 * 1000
        with store._connect() as conn:
            baseline = conn.execute("""SELECT h.* FROM exchange_history h
                JOIN (SELECT song_id, MAX(seq) AS seq FROM exchange_history WHERE recorded_ms < ? GROUP BY song_id) latest
                ON latest.seq = h.seq ORDER BY h.seq""", (start,)).fetchall()
            recent = conn.execute("SELECT * FROM exchange_history WHERE recorded_ms >= ? AND recorded_ms <= ? ORDER BY seq", (start, now)).fetchall()
        songs = {}
        artists = {}
        previous = {}
        totals = {}
        for row in baseline:
            backing = row["price_cents"] * row["held_shares"]
            songs[row["song_id"]] = {"price": [{"time": start, "value": row["price_cents"]}], "backing": [{"time": start, "value": backing}]}
            previous[row["song_id"]] = backing
            totals[row["artist_id"]] = totals.get(row["artist_id"], 0) + backing
        for artist_id, value in totals.items():
            artists[artist_id] = [{"time": start, "value": value}]
        for row in recent:
            timestamp = row["recorded_ms"]
            backing = row["price_cents"] * row["held_shares"]
            series = songs.setdefault(row["song_id"], {"price": [], "backing": []})
            series["price"].append({"time": timestamp, "value": row["price_cents"]})
            series["backing"].append({"time": timestamp, "value": backing})
            artist_id = row["artist_id"]
            totals[artist_id] = totals.get(artist_id, 0) + backing - previous.get(row["song_id"], 0)
            previous[row["song_id"]] = backing
            artists.setdefault(artist_id, []).append({"time": timestamp, "value": totals[artist_id]})
        return {"start": start, "end": now, "songs": songs, "artists": artists}

    def current_user(authorization: Annotated[Optional[str], Header()] = None) -> str:
        if not authorization or not authorization.startswith("Bearer "):
            raise HTTPException(status_code=401, detail="Bearer token required", headers={"WWW-Authenticate": "Bearer"})
        token_hash = hashlib.sha256(authorization[7:].encode()).hexdigest()
        with store._connect() as conn:
            row = conn.execute(
                "SELECT user_id FROM exchange_sessions WHERE token_hash = ? AND expires_at > ?",
                (token_hash, datetime.now(timezone.utc).isoformat()),
            ).fetchone()
        if not row:
            raise HTTPException(status_code=401, detail="Invalid or expired token", headers={"WWW-Authenticate": "Bearer"})
        return row["user_id"]

    @router.post("/register", status_code=status.HTTP_201_CREATED)
    def signup(payload: RegisterIn):
        with store._connect() as conn:
            register(conn, payload)
        return {"message": "Account created"}

    @router.post("/login")
    def login(payload: Credentials):
        with store._connect() as conn:
            user = conn.execute("SELECT * FROM exchange_users WHERE username = ?", (payload.username,)).fetchone()
            if not user or not verify_password(payload.password, user["password_hash"]):
                raise HTTPException(status_code=401, detail="Invalid username or password")
            token = secrets.token_urlsafe(32)
            expiry = (datetime.now(timezone.utc) + timedelta(hours=12)).isoformat()
            conn.execute("INSERT INTO exchange_sessions VALUES (?, ?, ?)",
                         (hashlib.sha256(token.encode()).hexdigest(), user["id"], expiry))
        return {"access_token": token, "token_type": "bearer", "expires_at": expiry}

    @router.post("/logout")
    def logout(user_id: Annotated[str, Depends(current_user)], authorization: Annotated[str, Header()]):
        with store._connect() as conn:
            conn.execute("DELETE FROM exchange_sessions WHERE token_hash = ? AND user_id = ?",
                         (hashlib.sha256(authorization[7:].encode()).hexdigest(), user_id))
        return {"message": "Signed out"}

    @router.get("/songs")
    def songs():
        with store._connect() as conn:
            return [dict(row) for row in conn.execute(
                """SELECT s.*, u.username AS artist FROM exchange_songs s
                   JOIN exchange_users u ON u.id = s.artist_id ORDER BY s.created_at DESC, s.id"""
            )]

    @router.get("/leaderboard")
    def leaderboard():
        with store._connect() as conn:
            songs = [
                {
                    **dict(row),
                    "investment_cents": int(row["price_cents"]) * int(row["held_shares"]),
                }
                for row in conn.execute(
                    """SELECT s.id, s.title, u.username AS artist,
                              s.price_cents, s.total_shares, COALESCE(h.held_shares, 0) AS held_shares
                       FROM exchange_songs s
                       JOIN exchange_users u ON u.id = s.artist_id
                       LEFT JOIN (SELECT song_id, SUM(quantity) AS held_shares FROM exchange_holdings GROUP BY song_id) h ON h.song_id = s.id
                       ORDER BY (s.price_cents * COALESCE(h.held_shares, 0)) DESC, s.title COLLATE NOCASE, s.id
                       LIMIT 10"""
                ).fetchall()
            ]
            artists = [
                dict(row)
                for row in conn.execute(
                    """SELECT u.id, u.username,
                              COALESCE(SUM(s.price_cents * COALESCE(h.held_shares, 0)), 0) AS investment_cents,
                              COUNT(s.id) AS songs_listed
                       FROM exchange_users u
                       JOIN exchange_songs s ON s.artist_id = u.id
                       LEFT JOIN (SELECT song_id, SUM(quantity) AS held_shares FROM exchange_holdings GROUP BY song_id) h ON h.song_id = s.id
                       GROUP BY u.id
                       ORDER BY investment_cents DESC, u.username ASC
                       LIMIT 10"""
                ).fetchall()
            ]
        return {"songs": songs, "artists": artists}

    @router.get("/me")
    def me(user_id: Annotated[str, Depends(current_user)]):
        with store._connect() as conn:
            user = conn.execute("SELECT id, username, role, balance_cents, debt_cents FROM exchange_users WHERE id = ?", (user_id,)).fetchone()
            funding = funding_estimate(conn, user_id) if user["role"] == "artist" else None
            holdings = [dict(row) for row in conn.execute(
                """SELECT h.song_id, h.quantity, s.title, s.price_cents FROM exchange_holdings h
                   JOIN exchange_songs s ON s.id = h.song_id WHERE h.user_id = ? AND h.quantity > 0""", (user_id,)
            )]
        limit = funding["estimate_cents"] // 5 if funding else 0
        return {**dict(user), "funding_estimate": funding, "credit_limit_cents": limit,
                "available_credit_cents": max(0, limit - user["debt_cents"]) * 100 // 105, "holdings": holdings}

    @router.post("/songs", status_code=status.HTTP_201_CREATED)
    def issue(payload: SongIn, user_id: Annotated[str, Depends(current_user)]):
        with store._connect() as conn:
            role = conn.execute("SELECT role FROM exchange_users WHERE id = ?", (user_id,)).fetchone()[0]
            if role != "artist":
                raise HTTPException(status_code=403, detail="Only artists can list songs")
            song_id = create_song(conn, user_id, payload)
        return {"id": song_id}

    @router.post("/songs/{song_id}/quote")
    def quote(song_id: str, payload: QuoteIn, user_id: Annotated[str, Depends(current_user)]):
        with store._connect() as conn:
            song = conn.execute("SELECT * FROM exchange_songs WHERE id = ?", (song_id,)).fetchone()
            if not song:
                raise HTTPException(status_code=404, detail="Song not found")
            return trade_quote(song, payload)

    @router.post("/songs/{song_id}/trades")
    def trade(song_id: str, payload: TradeIn, user_id: Annotated[str, Depends(current_user)]):
        with store._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            song = conn.execute("SELECT * FROM exchange_songs WHERE id = ?", (song_id,)).fetchone()
            if not song:
                raise HTTPException(status_code=404, detail="Song not found")
            if song["price_cents"] != payload.expected_price_cents or song["available_shares"] != payload.expected_available_shares:
                raise HTTPException(status_code=409, detail="Price changed; refresh the quote before trading")
            user = conn.execute("SELECT balance_cents FROM exchange_users WHERE id = ?", (user_id,)).fetchone()
            holding = conn.execute("SELECT quantity FROM exchange_holdings WHERE user_id = ? AND song_id = ?", (user_id, song_id)).fetchone()
            quote_result = trade_quote(song, payload)
            cost = quote_result["total_cents"]
            if cost != payload.expected_total_cents:
                raise HTTPException(status_code=409, detail="Quote changed; request a new quote before trading")
            if payload.side == "buy":
                if payload.quantity > song["available_shares"]:
                    raise HTTPException(status_code=400, detail="Not enough shares available")
                if cost > user["balance_cents"]:
                    raise HTTPException(status_code=400, detail="Insufficient virtual balance")
                delta = payload.quantity
            else:
                if not holding or payload.quantity > holding["quantity"]:
                    raise HTTPException(status_code=400, detail="Not enough shares owned")
                delta = -payload.quantity
            new_price = quote_result["new_price_cents"]
            conn.execute("UPDATE exchange_users SET balance_cents = balance_cents - ? WHERE id = ?", (cost if delta > 0 else -cost, user_id))
            conn.execute("UPDATE exchange_songs SET available_shares = available_shares - ?, previous_price_cents = price_cents, price_cents = ? WHERE id = ?", (delta, new_price, song_id))
            conn.execute("""INSERT INTO exchange_holdings (user_id, song_id, quantity) VALUES (?, ?, ?)
                            ON CONFLICT(user_id, song_id) DO UPDATE SET quantity = quantity + excluded.quantity""",
                         (user_id, song_id, delta))
            conn.execute("INSERT INTO exchange_trades (id, user_id, song_id, side, quantity, price_cents, new_price_cents) VALUES (?, ?, ?, ?, ?, ?, ?)",
                         (uuid.uuid4().hex, user_id, song_id, payload.side, payload.quantity, song["price_cents"], new_price))
            held_shares = conn.execute("SELECT COALESCE(SUM(quantity), 0) FROM exchange_holdings WHERE song_id = ?", (song_id,)).fetchone()[0]
            conn.execute("INSERT INTO exchange_history (song_id, artist_id, price_cents, held_shares, recorded_ms) VALUES (?, ?, ?, ?, ?)",
                         (song_id, song["artist_id"], new_price, held_shares, int(time.time() * 1000)))
        return {"execution_price_cents": song["price_cents"], "total_cents": cost, "new_price_cents": new_price}

    @router.post("/borrow")
    def borrow(payload: BorrowIn, user_id: Annotated[str, Depends(current_user)]):
        with store._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            user = conn.execute("SELECT role, debt_cents FROM exchange_users WHERE id = ?", (user_id,)).fetchone()
            if user["role"] != "artist":
                raise HTTPException(status_code=403, detail="Only artists can borrow virtual funds")
            fee = (payload.amount_cents + 19) // 20
            limit = funding_estimate(conn, user_id)["estimate_cents"] // 5
            if payload.amount_cents + fee > max(0, limit - user["debt_cents"]):
                raise HTTPException(status_code=400, detail="Amount exceeds available credit")
            conn.execute("UPDATE exchange_users SET debt_cents = debt_cents + ?, balance_cents = balance_cents + ? WHERE id = ?",
                         (payload.amount_cents + fee, payload.amount_cents, user_id))
            conn.execute("INSERT INTO exchange_borrow_requests (id, user_id, amount_cents, fee_cents, purpose) VALUES (?, ?, ?, ?, ?)",
                         (uuid.uuid4().hex, user_id, payload.amount_cents, fee, payload.purpose))
        return {"message": "Virtual funds borrowed", "fee_cents": fee}

    @router.post("/repay")
    def repay(payload: AmountIn, user_id: Annotated[str, Depends(current_user)]):
        with store._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            user = conn.execute("SELECT balance_cents, debt_cents FROM exchange_users WHERE id = ?", (user_id,)).fetchone()
            if payload.amount_cents > user["debt_cents"] or payload.amount_cents > user["balance_cents"]:
                raise HTTPException(status_code=400, detail="Amount exceeds debt or virtual balance")
            conn.execute("UPDATE exchange_users SET debt_cents = debt_cents - ?, balance_cents = balance_cents - ? WHERE id = ?",
                         (payload.amount_cents, payload.amount_cents, user_id))
        return {"message": "Virtual debt repaid"}

    return router
