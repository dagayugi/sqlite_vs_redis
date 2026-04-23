"""Single-client update benchmark — overwrite existing keys."""

import time

from client.sqlite import SQLiteClient
from client.redis import RedisClient


def seed_and_run(
    sqlite_client: SQLiteClient,
    redis_client: RedisClient,
    n: int,
) -> tuple[float, float]:
    items = [(f"key:{i}", "original") for i in range(n)]
    sqlite_client.set_many(items)
    redis_client.set_many(items)

    s = time.perf_counter()
    for i in range(n):
        sqlite_client.update(f"key:{i}", f"updated:{i}")
    st = time.perf_counter() - s

    s = time.perf_counter()
    for i in range(n):
        redis_client.update(f"key:{i}", f"updated:{i}")
    rt = time.perf_counter() - s

    return st, rt
