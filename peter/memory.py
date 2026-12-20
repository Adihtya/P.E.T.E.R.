"""Explicit preferences. No automatic transcript storage."""
from contextlib import closing
import os
from pathlib import Path
import re
import sqlite3

from .errors import AdapterError

DATABASE = Path(__file__).resolve().parents[1] / "private" / "preferences.sqlite3"


def key_name(text: str) -> str:
    key = " ".join(text.casefold().split())
    if not re.fullmatch(r"[a-z][a-z0-9 ]{0,47}", key):
        raise AdapterError("Use a short English preference name.")
    return key


class Preferences:
    def __init__(self, path: Path = DATABASE):
        self.path = path

    def _query(self, sql: str, args: tuple[str, ...]) -> str | None:
        path = self.path
        try:
            path.parent.mkdir(exist_ok=True, mode=0o700)
            if path.parent.is_symlink() or path.is_symlink():
                raise AdapterError("Unsafe memory location.")
            fd = os.open(path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
            try:
                info = os.fstat(fd)
                if not path.is_file() or info.st_uid != os.getuid() or info.st_mode & 0o077 or info.st_nlink != 1:
                    raise AdapterError("Memory must be an owner-only file.")
            finally:
                os.close(fd)
            with closing(sqlite3.connect(path, timeout=2)) as db, db:
                db.execute("PRAGMA secure_delete=ON")
                db.execute("CREATE TABLE IF NOT EXISTS preferences (name TEXT PRIMARY KEY, value TEXT NOT NULL)")
                row = db.execute(sql, args).fetchone()
                return row[0] if row else None
        except (OSError, sqlite3.Error) as exc:
            raise AdapterError("Local memory unavailable.") from exc

    def recall(self, key: str) -> str | None:
        return self._query("SELECT value FROM preferences WHERE name=?", (key_name(key),))

    def save(self, key: str, value: str) -> None:
        value = value.strip()
        if not value or len(value) > 120 or not value.isprintable():
            raise AdapterError("Use a short printable value.")
        self._query("INSERT OR REPLACE INTO preferences VALUES (?,?)", (key_name(key), value))

    def forget(self, key: str) -> None:
        self._query("DELETE FROM preferences WHERE name=?", (key_name(key),))
