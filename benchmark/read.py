"""Single-client read benchmark."""

import time

from client.sqlite import SQLiteClient
from client.redis import RedisClient


def run_sqlite(client: SQLiteClient, n: int) -> float:
    """Seed n records, read them back via SELECT, and return elapsed seconds."""
    client.set_many([(f"key:{i}", f"value:{i}") for i in range(n)])
    keys = [f"key:{i}" for i in range(n)]
    start = time.perf_counter()
    client.get_many(keys)
    return time.perf_counter() - start


def run_redis(client: RedisClient, n: int) -> float:
    """Seed n records, read them back via pipeline GET, and return elapsed seconds."""
    client.set_many([(f"key:{i}", f"value:{i}") for i in range(n)])
    keys = [f"key:{i}" for i in range(n)]
    start = time.perf_counter()
    client.get_many(keys)
    return time.perf_counter() - start
