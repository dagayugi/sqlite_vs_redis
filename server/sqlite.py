"""SQLite server management — in-memory and file-based."""

import os
import sqlite3
import tempfile
from contextlib import contextmanager
from typing import Generator

_DDL = """
CREATE TABLE IF NOT EXISTS kv (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS kv_ttl
    (key TEXT PRIMARY KEY, value TEXT NOT NULL, expires_at REAL NOT NULL);
"""


class SQLiteServer:
    """SQLite in-memory database server (single shared connection)."""

    def __init__(self) -> None:
        self._conn: sqlite3.Connection | None = None

    def start(self) -> None:
        self._conn = sqlite3.connect(":memory:", check_same_thread=False)
        self._conn.executescript(_DDL)
        self._conn.commit()

    def stop(self) -> None:
        if self._conn:
            self._conn.close()
            self._conn = None

    @property
    def connection(self) -> sqlite3.Connection:
        if self._conn is None:
            raise RuntimeError("SQLiteServer is not started. Call start() first.")
        return self._conn

    def flush(self) -> None:
        self.connection.execute("DELETE FROM kv")
        self.connection.execute("DELETE FROM kv_ttl")
        self.connection.commit()

    @contextmanager
    def session(self) -> Generator["SQLiteServer", None, None]:
        self.start()
        try:
            yield self
        finally:
            self.stop()


class SQLiteFileServer:
    """
    SQLite file-based server.

    WAL モードを有効化し、スレッドごとに独立した接続を持つ
    SQLiteFileClient と組み合わせることで並列読み取りが可能。
    """

    def __init__(self) -> None:
        self._path: str | None = None
        self._tmp_fd: int | None = None

    def start(self) -> None:
        self._tmp_fd, self._path = tempfile.mkstemp(suffix=".db", prefix="sqlite_bench_")
        os.close(self._tmp_fd)
        conn = sqlite3.connect(self._path)
        conn.execute("PRAGMA journal_mode=WAL")
        conn.executescript(_DDL)
        conn.commit()
        conn.close()

    def stop(self) -> None:
        for suffix in ("", "-wal", "-shm"):
            path = (self._path or "") + suffix
            try:
                os.unlink(path)
            except FileNotFoundError:
                pass
        self._path = None

    @property
    def path(self) -> str:
        if self._path is None:
            raise RuntimeError("SQLiteFileServer is not started. Call start() first.")
        return self._path

    def flush(self) -> None:
        conn = sqlite3.connect(self._path)
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("DELETE FROM kv")
        conn.execute("DELETE FROM kv_ttl")
        conn.commit()
        conn.close()

    @contextmanager
    def session(self) -> Generator["SQLiteFileServer", None, None]:
        self.start()
        try:
            yield self
        finally:
            self.stop()
