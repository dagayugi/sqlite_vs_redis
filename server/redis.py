"""Redis server connection pool management."""

from contextlib import contextmanager
from typing import Generator

import redis

from config import DEFAULT, Config


class RedisServer:
    """Redis connection pool wrapper."""

    def __init__(self, cfg: Config = DEFAULT) -> None:
        self._cfg = cfg
        self._pool: redis.ConnectionPool | None = None

    def start(self) -> None:
        self._pool = redis.ConnectionPool(
            host=self._cfg.redis_host,
            port=self._cfg.redis_port,
            decode_responses=True,
            max_connections=self._cfg.n_clients + 10,
        )
        redis.Redis(connection_pool=self._pool).ping()

    def stop(self) -> None:
        if self._pool:
            self._pool.disconnect()
            self._pool = None

    @property
    def pool(self) -> redis.ConnectionPool:
        if self._pool is None:
            raise RuntimeError("RedisServer is not started. Call start() first.")
        return self._pool

    def flush(self) -> None:
        redis.Redis(connection_pool=self.pool).flushdb()

    @contextmanager
    def session(self) -> Generator["RedisServer", None, None]:
        self.start()
        try:
            yield self
        finally:
            self.stop()
