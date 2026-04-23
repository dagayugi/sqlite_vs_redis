"""Redis client — thin wrapper around redis.Redis with pipeline support."""

import redis


class RedisClient:
    """Thin wrapper around redis.Redis with pipeline helpers."""

    def __init__(self, pool: redis.ConnectionPool) -> None:
        self._r = redis.Redis(connection_pool=pool)

    # ── Basic CRUD ────────────────────────────────────────────────────

    def set(self, key: str, value: str) -> None:
        self._r.set(key, value)

    def get(self, key: str) -> str | None:
        return self._r.get(key)  # type: ignore[return-value]

    def set_many(self, items: list[tuple[str, str]]) -> None:
        pipe = self._r.pipeline()
        for key, value in items:
            pipe.set(key, value)
        pipe.execute()

    def get_many(self, keys: list[str]) -> list[str | None]:
        pipe = self._r.pipeline()
        for key in keys:
            pipe.get(key)
        return pipe.execute()  # type: ignore[return-value]

    def update(self, key: str, value: str) -> None:
        self._r.set(key, value)

    def delete(self, key: str) -> None:
        self._r.delete(key)

    def delete_many(self, keys: list[str]) -> None:
        pipe = self._r.pipeline()
        for key in keys:
            pipe.delete(key)
        pipe.execute()

    # ── Counter ───────────────────────────────────────────────────────

    def increment(self, key: str) -> int:
        return self._r.incr(key)  # type: ignore[return-value]

    # ── Transaction ───────────────────────────────────────────────────

    def set_individual(self, key: str, value: str) -> None:
        """One SET per round trip — no pipeline."""
        self._r.set(key, value)

    def set_many_in_transaction(self, items: list[tuple[str, str]]) -> None:
        """MULTI/EXEC wrapping all SETs as one atomic transaction."""
        pipe = self._r.pipeline(transaction=True)
        for key, value in items:
            pipe.set(key, value)
        pipe.execute()

    # ── Prefix scan ───────────────────────────────────────────────────

    def scan_prefix(self, prefix: str) -> list[tuple[str, str]]:
        keys: list[str] = []
        cursor = 0
        while True:
            cursor, batch = self._r.scan(cursor, match=f"{prefix}*", count=1000)  # type: ignore[misc]
            keys.extend(batch)
            if cursor == 0:
                break
        if not keys:
            return []
        values = self._r.mget(keys)
        return list(zip(keys, [v or "" for v in values]))

    # ── TTL ───────────────────────────────────────────────────────────

    def set_with_ttl(self, key: str, value: str, ttl_seconds: float) -> None:
        self._r.set(key, value, ex=int(ttl_seconds))

    def get_ttl(self, key: str) -> str | None:
        return self._r.get(key)  # type: ignore[return-value]
