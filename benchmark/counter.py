"""Atomic counter increment benchmark.

SQLite: INSERT ... ON CONFLICT DO UPDATE SET value = CAST(value AS INTEGER) + 1
Redis : INCR key
"""

import time

from client.sqlite import SQLiteClient
from client.redis import RedisClient

COUNTER_KEY = "counter:global"


def run_sqlite(client: SQLiteClient, n: int) -> float:
    """Increment a single counter n times and return elapsed seconds."""
    start = time.perf_counter()
    for _ in range(n):
        client.increment(COUNTER_KEY)
    return time.perf_counter() - start


def run_redis(client: RedisClient, n: int) -> float:
    """INCR a single counter n times and return elapsed seconds."""
    start = time.perf_counter()
    for _ in range(n):
        client.increment(COUNTER_KEY)
    return time.perf_counter() - start
