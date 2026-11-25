import json
import os
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[1]


class ExchangeIntegrationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        env = os.environ.copy()
        cls.db_path = str(Path(cls.temp.name) / "market.db")
        env["EPOCH_MARKET_DB_PATH"] = cls.db_path
        seed = subprocess.run([sys.executable, "seed_demo.py"], cwd=ROOT, env=env, capture_output=True, text=True)
        if seed.returncode:
            raise RuntimeError(seed.stderr)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        cls.base = f"http://127.0.0.1:{port}"
        cls.process = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(port), "--timeout-graceful-shutdown", "2"], cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for attempt in range(100):
            try:
                cls.request("GET", "/health")
                break
            except URLError:
                time.sleep(0.05)
        else:
            cls.tearDownClass()
            raise RuntimeError("Market server did not start")

    @classmethod
    def tearDownClass(cls):
        cls.process.terminate()
        cls.process.wait(timeout=10)
        cls.temp.cleanup()

    @classmethod
    def request(cls, method, path, body=None, token=None, headers=None):
        request_headers = dict(headers or {})
        data = None
        if body is not None:
            data = json.dumps(body).encode()
            request_headers["Content-Type"] = "application/json"
        if token:
            request_headers["Authorization"] = f"Bearer {token}"
        req = Request(cls.base + path, data=data, method=method, headers=request_headers)
        try:
            response = urlopen(req, timeout=5)
        except HTTPError as exc:
            response = exc
        with response:
            raw = response.read()
            result = json.loads(raw) if raw and "application/json" in response.headers.get("Content-Type", "") else None
            return response.status, result, response.headers

    def login(self, username, password):
        code, result, _ = self.request("POST", "/v1/exchange/login", {"username": username, "password": password})
        self.assertEqual(code, 200)
        return result["access_token"]

    def quoted_order(self, song_id, token, side, quantity):
        path = f"/v1/exchange/songs/{song_id}"
        code, quote, _ = self.request("POST", path + "/quote", {"side": side, "quantity": quantity}, token)
        self.assertEqual(code, 200)
        return {"side": side, "quantity": quantity, "expected_price_cents": quote["price_cents"],
                "expected_available_shares": quote["available_shares"], "expected_total_cents": quote["total_cents"]}, quote

    def test_exchange_funding_and_history(self):
        prefix = "/v1/exchange"
        self.assertEqual(self.request("GET", prefix + "/me")[0], 401)
        code, _, headers = self.request("OPTIONS", prefix + "/songs", headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "authorization,content-type"})
        self.assertEqual(code, 200)
        self.assertEqual(headers["Access-Control-Allow-Origin"], "http://localhost:5173")
        artist = self.login("mira", "Mira-demo-2026")
        buyer = self.login("jordan", "Jordan-demo-2026")
        _, account, _ = self.request("GET", prefix + "/me", token=artist)
        self.assertEqual(account["funding_estimate"]["estimate_cents"], 250000)
        self.assertEqual(account["available_credit_cents"], 47619)
        self.assertEqual(self.request("POST", prefix + "/songs", {"title": "Nope"}, buyer)[0], 403)
        self.assertEqual(self.request("POST", prefix + "/borrow", {"amount_cents": 1, "purpose": "Marketing campaign"}, buyer)[0], 403)
        self.assertEqual(self.request("POST", prefix + "/borrow", {"amount_cents": 100, "purpose": "short"}, artist)[0], 422)
        self.assertEqual(self.request("POST", prefix + "/borrow", {"amount_cents": 47620, "purpose": "Marketing campaign"}, artist)[0], 400)
        code, loan, _ = self.request("POST", prefix + "/borrow", {"amount_cents": 47619, "purpose": "Marketing campaign"}, artist)
        self.assertEqual((code, loan["fee_cents"]), (200, 2381))
        _, account, _ = self.request("GET", prefix + "/me", token=artist)
        self.assertEqual((account["debt_cents"], account["available_credit_cents"]), (50000, 0))
        self.assertEqual(self.request("POST", prefix + "/repay", {"amount_cents": 1000}, artist)[0], 200)
        with sqlite3.connect(self.db_path) as conn:
            self.assertEqual(conn.execute("SELECT amount_cents, fee_cents, purpose FROM exchange_borrow_requests").fetchone(), (47619, 2381, "Marketing campaign"))

        _, songs, _ = self.request("GET", prefix + "/songs")
        song_id = songs[0]["id"]
        path = f"{prefix}/songs/{song_id}"
        self.assertEqual(self.request("POST", path + "/quote", {"side": "buy", "quantity": 5001}, buyer)[0], 400)
        stream = urlopen(self.base + prefix + "/events", timeout=5)
        self.addCleanup(stream.close)
        self.assertEqual(stream.readline(), b"data: refresh\n")
        self.assertEqual(stream.readline(), b"\n")
        order, quote = self.quoted_order(song_id, buyer, "buy", 200)
        self.assertEqual((quote["total_cents"], quote["new_price_cents"]), (2020, 10))
        code, result, _ = self.request("POST", path + "/trades", order, buyer)
        self.assertEqual((code, result["total_cents"]), (200, 2020))
        self.assertEqual(stream.readline(), b"data: refresh\n")
        self.assertEqual(stream.readline(), b"\n")
        stream.close()
        self.assertEqual(self.request("POST", path + "/trades", order, buyer)[0], 409)
        _, account, _ = self.request("GET", prefix + "/me", token=artist)
        self.assertEqual(account["funding_estimate"]["supporters"], 1)
        self.assertEqual(account["funding_estimate"]["activity_cents"], 2000)
        _, leaderboard, _ = self.request("GET", prefix + "/leaderboard")
        self.assertEqual(leaderboard["songs"][0]["investment_cents"], 2000)
        for period in ("day", "week", "month"):
            _, trends, _ = self.request("GET", prefix + "/trends?period=" + period)
            self.assertEqual(trends["songs"][song_id]["backing"][-1]["value"], 2000)
        sell, sell_quote = self.quoted_order(song_id, buyer, "sell", 200)
        self.assertLessEqual(sell_quote["total_cents"], quote["total_cents"])
        self.assertEqual(self.request("POST", path + "/trades", sell, buyer)[0], 200)
        _, buyer_account, _ = self.request("GET", prefix + "/me", token=buyer)
        self.assertLessEqual(buyer_account["balance_cents"], 100000)
        self.assertEqual(buyer_account["holdings"], [])
        self.assertEqual(self.request("POST", path + "/trades", sell, buyer)[0], 409)

        order, _ = self.quoted_order(song_id, buyer, "buy", 1)
        with ThreadPoolExecutor(max_workers=2) as pool:
            codes = list(pool.map(lambda _: self.request("POST", path + "/trades", order, buyer)[0], range(2)))
        self.assertEqual(sorted(codes), [200, 409])
        self.assertEqual(self.request("POST", prefix + "/logout", {}, buyer)[0], 200)
        self.assertEqual(self.request("GET", prefix + "/me", token=buyer)[0], 401)

    def test_full_float_round_trip(self):
        prefix = "/v1/exchange"
        self.assertEqual(self.request("POST", prefix + "/register", {"username": "new_artist", "password": "new-password-123", "role": "artist"})[0], 201)
        artist = self.login("new_artist", "new-password-123")
        _, song, _ = self.request("POST", prefix + "/songs", {"title": "Full float"}, artist)
        path = f"{prefix}/songs/{song['id']}"
        buy, buy_quote = self.quoted_order(song["id"], artist, "buy", 5000)
        self.assertEqual((buy_quote["total_cents"], buy_quote["new_price_cents"]), (62500, 15))
        self.assertEqual(self.request("POST", path + "/trades", buy, artist)[0], 200)
        sell, sell_quote = self.quoted_order(song["id"], artist, "sell", 5000)
        self.assertEqual((sell_quote["total_cents"], sell_quote["new_price_cents"]), (62500, 10))
        self.assertEqual(self.request("POST", path + "/trades", sell, artist)[0], 200)
        _, account, _ = self.request("GET", prefix + "/me", token=artist)
        self.assertEqual((account["balance_cents"], account["holdings"]), (100000, []))

    def test_full_float_and_legacy_anchor(self):
        from app.db import SqliteMarketStore
        from app.exchange import QuoteIn, initialize, trade_quote

        with tempfile.TemporaryDirectory() as directory:
            store = SqliteMarketStore(str(Path(directory) / "legacy.db"))
            store.init()
            with store._connect() as conn:
                conn.execute("CREATE TABLE exchange_songs (id TEXT PRIMARY KEY, artist_id TEXT NOT NULL, title TEXT NOT NULL, total_shares INTEGER NOT NULL, available_shares INTEGER NOT NULL, price_cents INTEGER NOT NULL, previous_price_cents INTEGER NOT NULL, created_at TEXT NOT NULL DEFAULT (datetime('now')))")
                conn.execute("INSERT INTO exchange_songs (id, artist_id, title, total_shares, available_shares, price_cents, previous_price_cents) VALUES ('old', 'artist', 'Old', 10000, 5000, 2250, 2250)")
            initialize(store)
            initialize(store)
            with store._connect() as conn:
                song = conn.execute("SELECT * FROM exchange_songs WHERE id = 'old'").fetchone()
                quote = trade_quote(song, QuoteIn(side="buy", quantity=200))
                self.assertEqual(quote["new_price_cents"], 2295)
                self.assertEqual(trade_quote(song, QuoteIn(side="buy", quantity=5000))["new_price_cents"], 3375)
                self.assertEqual((song["price_cents"], song["available_shares"]), (2250, 5000))
                conn.execute("UPDATE exchange_songs SET available_shares = 4800, curve_anchor_available = 4800 WHERE id = 'old'")
                song = conn.execute("SELECT * FROM exchange_songs WHERE id = 'old'").fetchone()
                self.assertEqual(trade_quote(song, QuoteIn(side="sell", quantity=200))["new_price_cents"], 2205)

    def test_sse_shutdown_timeout(self):
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        env = os.environ.copy()
        env["EPOCH_MARKET_DB_PATH"] = self.db_path
        process = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(port), "--timeout-graceful-shutdown", "2"], cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        stream = None
        try:
            for attempt in range(100):
                try:
                    stream = urlopen(f"http://127.0.0.1:{port}/v1/exchange/events", timeout=5)
                    break
                except URLError:
                    time.sleep(0.05)
            self.assertIsNotNone(stream)
            self.assertEqual(stream.readline(), b"data: refresh\n")
            process.terminate()
            process.wait(timeout=6)
        finally:
            if stream is not None:
                stream.close()
            if process.poll() is None:
                process.kill()
                process.wait(timeout=5)


if __name__ == "__main__":
    unittest.main()
