import base64
import hashlib
import os
import sqlite3
from pathlib import Path
from datetime import datetime, timezone
from cryptography.fernet import Fernet, InvalidToken

class VaultAuthError(Exception):
    """Неверный мастер-пароль или повреждённая запись в сейфе."""

def derive_key(master_password: str, salt: bytes) -> bytes:
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        master_password.encode("utf-8"),
        salt,
        iterations=200_000,
    )
    return base64.urlsafe_b64encode(digest)



class SecretVault:
    def __init__(self, db_path: Path, salt_path: Path | None = None):
        self.db_path = db_path
        self.salt_path = salt_path or db_path.with_suffix(".salt")
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.salt = self._load_or_create_salt()
        self._init_db()

    def _load_or_create_salt(self) -> bytes:
        if self.salt_path.exists():
            return self.salt_path.read_bytes()
        salt = os.urandom(16)
        self.salt_path.write_bytes(salt)
        return salt

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS secrets (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    label TEXT NOT NULL UNIQUE,
                    cipher_text TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )

    def save_secret(self, label: str, secret: str, master_password: str) -> None:
        clean_label = label.strip()
        if not clean_label or not secret:
            return

        key = derive_key(master_password, self.salt)
        cipher_text = Fernet(key).encrypt(secret.encode("utf-8")).decode("utf-8")
        now = datetime.now(timezone.utc).isoformat()

        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO secrets (label, cipher_text, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(label) DO UPDATE SET
                    cipher_text = excluded.cipher_text,
                    updated_at = excluded.updated_at
                """,
                (clean_label, cipher_text, now),
            )


    def reveal_secret(self, label: str, master_password: str) -> str | None:
        clean_label = label.strip()
        if not clean_label:
            return None

        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT cipher_text
                FROM secrets
                WHERE label = ?
                """,
                (clean_label,),
            ).fetchone()

        if row is None:
            return None

        key = derive_key(master_password, self.salt)
        cipher_bytes = row[0].encode("utf-8")
        try:
            return Fernet(key).decrypt(cipher_bytes).decode("utf-8")
        except InvalidToken as exc:
            raise VaultAuthError("Неверный мастер-пароль или данные повреждены") from exc

    def list_labels(self) -> list[str]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT label FROM secrets ORDER BY label COLLATE NOCASE ASC"
            ).fetchall()
        return [row[0] for row in rows]

    def delete_secret(self, label: str) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM secrets WHERE label = ?", (label,))
            conn.commit()
        return cur.rowcount > 0
