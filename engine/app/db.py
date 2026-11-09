from __future__ import annotations

import json
import os
import sqlite3
import time
from dataclasses import dataclass
from typing import Any


SCHEMA = """
PRAGMA journal_mode=WAL;
PRAGMA foreign_keys=ON;

CREATE TABLE IF NOT EXISTS rag_documents (
  id TEXT PRIMARY KEY,
  kind TEXT NOT NULL,
  text TEXT NOT NULL,
  metadata_json TEXT NOT NULL DEFAULT '{}',
  embedding_json TEXT,
  embedding_norm REAL,
  created_at INTEGER NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_rag_documents_created_at ON rag_documents(created_at);
"""


@dataclass(frozen=True)
class SqliteStore:
    db_path: str

    def connect(self) -> sqlite3.Connection:
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def init(self) -> None:
        with self.connect() as conn:
            conn.executescript(SCHEMA)

    def upsert_document(
        self,
        *,
        doc_id: str,
        kind: str,
        text: str,
        metadata: dict[str, Any] | None = None,
        embedding: list[float] | None = None,
        embedding_norm: float | None = None,
    ) -> None:
        meta = metadata or {}
        now = int(time.time())
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO rag_documents (id, kind, text, metadata_json, embedding_json, embedding_norm, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                  kind=excluded.kind,
                  text=excluded.text,
                  metadata_json=excluded.metadata_json,
                  embedding_json=excluded.embedding_json,
                  embedding_norm=excluded.embedding_norm
                """,
                (
                    doc_id,
                    kind,
                    text,
                    json.dumps(meta, ensure_ascii=False),
                    json.dumps(embedding, ensure_ascii=False) if embedding is not None else None,
                    embedding_norm,
                    now,
                ),
            )

    def list_recent(self, *, kind: str | None = None, limit: int = 200) -> list[dict[str, Any]]:
        limit = max(1, min(limit, 2000))
        with self.connect() as conn:
            if kind:
                rows = conn.execute(
                    "SELECT id, kind, text, metadata_json, embedding_json, embedding_norm, created_at FROM rag_documents WHERE kind=? ORDER BY created_at DESC LIMIT ?",
                    (kind, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT id, kind, text, metadata_json, embedding_json, embedding_norm, created_at FROM rag_documents ORDER BY created_at DESC LIMIT ?",
                    (limit,),
                ).fetchall()

        out: list[dict[str, Any]] = []
        for r in rows:
            out.append(
                {
                    "id": r["id"],
                    "kind": r["kind"],
                    "text": r["text"],
                    "metadata": json.loads(r["metadata_json"] or "{}"),
                    "embedding": json.loads(r["embedding_json"]) if r["embedding_json"] else None,
                    "embedding_norm": r["embedding_norm"],
                    "created_at": r["created_at"],
                }
            )
        return out

