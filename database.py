"""SQLite persistence for Sketchify creations."""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

DB_PATH = Path(__file__).resolve().parent / "sketchify.db"


@contextmanager
def _get_db() -> Iterator[sqlite3.Connection]:
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    try:
        with connection:
            yield connection
    finally:
        connection.close()


def initialise_database() -> None:
    with _get_db() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS creations (
                id TEXT PRIMARY KEY,
                prompt TEXT NOT NULL,
                style TEXT NOT NULL,
                width INTEGER NOT NULL,
                height INTEGER NOT NULL,
                seed INTEGER,
                filename TEXT NOT NULL UNIQUE,
                created_at TEXT NOT NULL,
                favorite INTEGER NOT NULL DEFAULT 0
            )
        """)


def _serialise(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "prompt": row["prompt"],
        "style": row["style"],
        "width": row["width"],
        "height": row["height"],
        "seed": row["seed"],
        "image": f"/static/generated/{row['filename']}",
        "createdAt": row["created_at"],
        "favorite": bool(row["favorite"]),
    }


def get_creations() -> list[dict]:
    with _get_db() as db:
        rows = db.execute(
            "SELECT * FROM creations ORDER BY created_at DESC LIMIT 100"
        ).fetchall()
    return [_serialise(row) for row in rows]


def save_creation(
    creation_id: str,
    prompt: str,
    style: str,
    width: int,
    height: int,
    seed: int | None,
    filename: str,
    created_at: str,
) -> dict:
    with _get_db() as db:
        db.execute(
            """INSERT INTO creations
                (id, prompt, style, width, height, seed, filename, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (creation_id, prompt, style, width, height, seed, filename, created_at),
        )
        row = db.execute(
            "SELECT * FROM creations WHERE id = ?", (creation_id,)
        ).fetchone()
    return _serialise(row)


def toggle_favorite(creation_id: str) -> bool | None:
    with _get_db() as db:
        row = db.execute(
            "SELECT favorite FROM creations WHERE id = ?", (creation_id,)
        ).fetchone()
        if row is None:
            return None
        new_value = 0 if row["favorite"] else 1
        db.execute(
            "UPDATE creations SET favorite = ? WHERE id = ?",
            (new_value, creation_id),
        )
    return bool(new_value)


def delete_creation(creation_id: str) -> str | None:
    with _get_db() as db:
        row = db.execute(
            "SELECT filename FROM creations WHERE id = ?", (creation_id,)
        ).fetchone()
        if row is None:
            return None
        filename = row["filename"]
        db.execute("DELETE FROM creations WHERE id = ?", (creation_id,))
    return filename
