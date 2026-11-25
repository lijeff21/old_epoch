"""Create local-only demo accounts and five listings without overwriting existing data."""

from app.config import get_settings
from app.db import SqliteMarketStore
from app.exchange import RegisterIn, SongIn, create_song, initialize, register


def main() -> None:
    store = SqliteMarketStore(get_settings().db_path)
    store.init()
    initialize(store)
    accounts = [
        ("mira", "Mira-demo-2026", "artist"),
        ("alex", "Alex-demo-2026", "artist"),
        ("jordan", "Jordan-demo-2026", "fan"),
        ("sam", "Sam-demo-2026", "fan"),
        ("taylor", "Taylor-demo-2026", "artist"),
    ]
    with store._connect() as conn:
        conn.execute("BEGIN IMMEDIATE")
        for username, _, _ in accounts:
            if conn.execute("SELECT 1 FROM exchange_users WHERE username = ?", (username,)).fetchone():
                raise SystemExit(f"Demo account '{username}' already exists; no accounts were created.")
        users = {
            username: register(conn, RegisterIn(username=username, password=password, role=role))
            for username, password, role in accounts
        }
        for title in ("Glasshouse", "Blue Hour", "Soft Signal", "Golden Thread", "Afterglow"):
            create_song(conn, users["mira"], SongIn(title=title))
    print("Created five demo accounts and Mira's five song listings.")


if __name__ == "__main__":
    main()
