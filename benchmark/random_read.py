"""Single-client random-access read benchmark."""

import random
import time

from client.sqlite import SQLiteClient
from client.redis import RedisClient

_RNG = random.Random(42)


def seed_and_run(
    sqlite_client: SQLiteClient,
    redis_client: RedisClient,
    n: int,
) -> tuple[float, float]:
    items = [(f"key:{i}", f"value:{i}") for i in range(n)]
    sqlite_client.set_many(items)
    redis_client.set_many(items)

    keys = [f"key:{_RNG.randint(0, n - 1)}" for _ in range(n)]

    s = time.perf_counter()
    for key in keys:
        sqlite_client.get(key)
    st = time.perf_counter() - s

    s = time.perf_counter()
    for key in keys:
        redis_client.get(key)
    rt = time.perf_counter() - s

    return st, rt
