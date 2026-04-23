"""Single-client write benchmark."""

import time

from client.sqlite import SQLiteClient
from client.redis import RedisClient


def run_sqlite(client: SQLiteClient, n: int) -> float:
    """Insert n records via executemany and return elapsed seconds."""
    items = [(f"key:{i}", f"value:{i}") for i in range(n)]
    start = time.perf_counter()
    client.set_many(items)
    return time.perf_counter() - start


def run_redis(client: RedisClient, n: int) -> float:
    """SET n records via pipeline and return elapsed seconds."""
    items = [(f"key:{i}", f"value:{i}") for i in range(n)]
    start = time.perf_counter()
    client.set_many(items)
    return time.perf_counter() - start
