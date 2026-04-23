"""Single-client delete benchmark."""

import time

from client.sqlite import SQLiteClient
from client.redis import RedisClient


def seed_and_run(
    sqlite_client: SQLiteClient,
    redis_client: RedisClient,
    n: int,
) -> tuple[float, float]:
    items = [(f"key:{i}", f"value:{i}") for i in range(n)]
    sqlite_client.set_many(items)
    redis_client.set_many(items)

    keys = [f"key:{i}" for i in range(n)]

    s = time.perf_counter()
    sqlite_client.delete_many(keys)
    st = time.perf_counter() - s

    s = time.perf_counter()
    redis_client.delete_many(keys)
    rt = time.perf_counter() - s

    return st, rt
