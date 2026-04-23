"""SQLite clients — in-memory and file-based."""

import sqlite3
import threading
import time


class SQLiteClient:
    """
    Thread-safe client for the shared SQLite in-memory connection.

    :memory: は WAL 非対応のため、読み書き両方をクラスレベルの
    ロックで直列化する。
    """

    _lock = threading.Lock()

    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn

    # ── Basic CRUD ────────────────────────────────────────────────────

    def set(self, key: str, value: str) -> None:
        with self._lock:
            self._conn.execute(
                "INSERT OR REPLACE INTO kv (key, value) VALUES (?, ?)", (key, value)
            )
            self._conn.commit()

    def get(self, key: str) -> str | None:
        with self._lock:
            row = self._conn.execute(
                "SELECT value FROM kv WHERE key = ?", (key,)
            ).fetchone()
        return row[0] if row else None

    def set_many(self, items: list[tuple[str, str]]) -> None:
        with self._lock:
            self._conn.executemany(
                "INSERT OR REPLACE INTO kv (key, value) VALUES (?, ?)", items
            )
            self._conn.commit()

    def get_many(self, keys: list[str]) -> list[str | None]:
        return [self.get(k) for k in keys]

    def update(self, key: str, value: str) -> None:
        with self._lock:
            self._conn.execute(
                "UPDATE kv SET value = ? WHERE key = ?", (value, key)
            )
            self._conn.commit()

    def delete(self, key: str) -> None:
        with self._lock:
            self._conn.execute("DELETE FROM kv WHERE key = ?", (key,))
            self._conn.commit()

    def delete_many(self, keys: list[str]) -> None:
        with self._lock:
            self._conn.executemany(
                "DELETE FROM kv WHERE key = ?", [(k,) for k in keys]
            )
            self._conn.commit()

    # ── Counter ───────────────────────────────────────────────────────

    def increment(self, key: str) -> int:
        with self._lock:
            self._conn.execute(
                "INSERT INTO kv (key, value) VALUES (?, '0') "
                "ON CONFLICT(key) DO UPDATE SET value = CAST(value AS INTEGER) + 1",
                (key,)
            )
            self._conn.commit()
            row = self._conn.execute(
                "SELECT value FROM kv WHERE key = ?", (key,)
            ).fetchone()
            return int(row[0])

    # ── Transaction ───────────────────────────────────────────────────

    def set_individual(self, key: str, value: str) -> None:
        with self._lock:
            self._conn.execute(
                "INSERT OR REPLACE INTO kv (key, value) VALUES (?, ?)", (key, value)
            )
            self._conn.commit()

    def set_many_in_transaction(self, items: list[tuple[str, str]]) -> None:
        with self._lock:
            self._conn.execute("BEGIN")
            self._conn.executemany(
                "INSERT OR REPLACE INTO kv (key, value) VALUES (?, ?)", items
            )
            self._conn.execute("COMMIT")

    # ── Prefix scan ───────────────────────────────────────────────────

    def scan_prefix(self, prefix: str) -> list[tuple[str, str]]:
        with self._lock:
            return self._conn.execute(
                "SELECT key, value FROM kv WHERE key LIKE ?", (f"{prefix}%",)
            ).fetchall()

    # ── TTL ───────────────────────────────────────────────────────────

    def set_with_ttl(self, key: str, value: str, ttl_seconds: float) -> None:
        expires_at = time.time() + ttl_seconds
        with self._lock:
            self._conn.execute(
                "INSERT OR REPLACE INTO kv_ttl (key, value, expires_at) VALUES (?, ?, ?)",
                (key, value, expires_at)
            )
            self._conn.commit()

    def get_ttl(self, key: str) -> str | None:
        with self._lock:
            row = self._conn.execute(
                "SELECT value FROM kv_ttl WHERE key = ? AND expires_at > ?",
                (key, time.time())
            ).fetchone()
        return row[0] if row else None


class SQLiteFileClient:
    """
    SQLite file-based client (WAL モード).

    スレッドごとに独立した接続を開くことで、WAL による並列読み取りを活用する。
    書き込みはクラスレベルのロックで直列化し、競合を防ぐ。
    読み取りにはロックを使用しないため、並列 Read で :memory: より速くなりうる。
    """

    _write_lock = threading.Lock()

    def __init__(self, path: str) -> None:
        self._path = path
        self._conn = sqlite3.connect(path, check_same_thread=False, timeout=30)
        self._conn.execute("PRAGMA journal_mode=WAL")

    def close(self) -> None:
        self._conn.close()

    # ── Basic CRUD ────────────────────────────────────────────────────

    def set(self, key: str, value: str) -> None:
        with self._write_lock:
            self._conn.execute(
                "INSERT OR REPLACE INTO kv (key, value) VALUES (?, ?)", (key, value)
            )
            self._conn.commit()

    def get(self, key: str) -> str | None:
        row = self._conn.execute(
            "SELECT value FROM kv WHERE key = ?", (key,)
        ).fetchone()
        return row[0] if row else None

    def set_many(self, items: list[tuple[str, str]]) -> None:
        with self._write_lock:
            self._conn.executemany(
                "INSERT OR REPLACE INTO kv (key, value) VALUES (?, ?)", items
            )
            self._conn.commit()

    def get_many(self, keys: list[str]) -> list[str | None]:
        return [self.get(k) for k in keys]

    def update(self, key: str, value: str) -> None:
        with self._write_lock:
            self._conn.execute(
                "UPDATE kv SET value = ? WHERE key = ?", (value, key)
            )
            self._conn.commit()

    def delete(self, key: str) -> None:
        with self._write_lock:
            self._conn.execute("DELETE FROM kv WHERE key = ?", (key,))
            self._conn.commit()

    def delete_many(self, keys: list[str]) -> None:
        with self._write_lock:
            self._conn.executemany(
                "DELETE FROM kv WHERE key = ?", [(k,) for k in keys]
            )
            self._conn.commit()

    # ── Counter ───────────────────────────────────────────────────────

    def increment(self, key: str) -> int:
        with self._write_lock:
            self._conn.execute(
                "INSERT INTO kv (key, value) VALUES (?, '0') "
                "ON CONFLICT(key) DO UPDATE SET value = CAST(value AS INTEGER) + 1",
                (key,)
            )
            self._conn.commit()
            row = self._conn.execute(
                "SELECT value FROM kv WHERE key = ?", (key,)
            ).fetchone()
            return int(row[0])

    # ── Transaction ───────────────────────────────────────────────────

    def set_individual(self, key: str, value: str) -> None:
        with self._write_lock:
            self._conn.execute(
                "INSERT OR REPLACE INTO kv (key, value) VALUES (?, ?)", (key, value)
            )
            self._conn.commit()

    def set_many_in_transaction(self, items: list[tuple[str, str]]) -> None:
        with self._write_lock:
            self._conn.execute("BEGIN")
            self._conn.executemany(
                "INSERT OR REPLACE INTO kv (key, value) VALUES (?, ?)", items
            )
            self._conn.execute("COMMIT")

    # ── Prefix scan ───────────────────────────────────────────────────

    def scan_prefix(self, prefix: str) -> list[tuple[str, str]]:
        return self._conn.execute(
            "SELECT key, value FROM kv WHERE key LIKE ?", (f"{prefix}%",)
        ).fetchall()

    # ── TTL ───────────────────────────────────────────────────────────

    def set_with_ttl(self, key: str, value: str, ttl_seconds: float) -> None:
        expires_at = time.time() + ttl_seconds
        with self._write_lock:
            self._conn.execute(
                "INSERT OR REPLACE INTO kv_ttl (key, value, expires_at) VALUES (?, ?, ?)",
                (key, value, expires_at)
            )
            self._conn.commit()

    def get_ttl(self, key: str) -> str | None:
        row = self._conn.execute(
            "SELECT value FROM kv_ttl WHERE key = ? AND expires_at > ?",
            (key, time.time())
        ).fetchone()
        return row[0] if row else None
