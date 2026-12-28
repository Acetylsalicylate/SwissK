from pathlib import Path
import sqlite3
from datetime import datetime, timezone


class HistoryStorage:
    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()


    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)


    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    kind TEXT NOT NULL,
                    content TEXT NOT NULL UNIQUE,
                    updated_at TEXT NOT NULL
                )
                """
            )


    def save(self, content: str, kind: str = "text") -> None:
        clean = content.strip()
        if not clean:
            return

        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO history (kind, content, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(content) DO UPDATE SET
                    kind = excluded.kind,
                    updated_at = excluded.updated_at
                """,
                (kind, clean, now),
            )


    def list_recent(self, limit: int = 50) -> list[tuple[str, str, str]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT kind, content, updated_at
                FROM history
                ORDER BY updated_at DESC, id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return rows

    def delete_by_content(self, content: str) -> int:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM history WHERE content = ?", (content,))
            conn.commit()
        return cur.rowcount




