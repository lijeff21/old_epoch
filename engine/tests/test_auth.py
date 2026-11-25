import hashlib
import os
import sqlite3
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from fastapi import HTTPException

from app.auth import require_artist


class ArtistAuthorizationTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.db = Path(self.temp.name) / "market.db"
        self.env = patch.dict(os.environ, {"EPOCH_MARKET_DB_PATH": str(self.db)})
        self.env.start()
        self.addCleanup(self.env.stop)
        with sqlite3.connect(self.db) as conn:
            conn.executescript("""
                CREATE TABLE exchange_users (id TEXT PRIMARY KEY, role TEXT NOT NULL);
                CREATE TABLE exchange_sessions (token_hash TEXT PRIMARY KEY, user_id TEXT, expires_at TEXT);
                INSERT INTO exchange_users VALUES ('artist', 'artist'), ('fan', 'fan');
            """)
            for token, role, delta in (("artist-token", "artist", 1), ("fan-token", "fan", 1), ("expired-token", "artist", -1)):
                conn.execute("INSERT INTO exchange_sessions VALUES (?, ?, ?)", (
                    hashlib.sha256(token.encode()).hexdigest(), role,
                    (datetime.now(timezone.utc) + timedelta(hours=delta)).isoformat(),
                ))

    def assert_rejected(self, authorization, status):
        with self.assertRaises(HTTPException) as raised:
            require_artist(authorization)
        self.assertEqual(raised.exception.status_code, status)

    def test_artist_and_fan_access(self):
        self.assertIsNone(require_artist("Bearer artist-token"))
        self.assert_rejected("Bearer fan-token", 403)

    def test_missing_invalid_expired_and_revoked_sessions(self):
        for token in (None, "Bearer ", "Bearer unknown", "Bearer expired-token"):
            self.assert_rejected(token, 401)
        with sqlite3.connect(self.db) as conn:
            conn.execute("DELETE FROM exchange_sessions WHERE user_id = 'artist'")
        self.assert_rejected("Bearer artist-token", 401)

    def test_missing_database_fails_closed(self):
        self.db.unlink()
        self.assert_rejected("Bearer artist-token", 503)


if __name__ == "__main__":
    unittest.main()
