"""Single-client random-access write benchmark."""

import random
import time

from client.sqlite import SQLiteClient
from client.redis import RedisClient

_RNG = random.Random(42)


def run_sqlite(client: SQLiteClient, n: int) -> float:
    """Write n records with random keys and return elapsed seconds."""
    start = time.perf_counter()
    for i in range(n):
        client.set(f"key:{_RNG.randint(0, n - 1)}", f"value:{i}")
    return time.perf_counter() - start


def run_redis(client: RedisClient, n: int) -> float:
    """Write n records with random keys and return elapsed seconds."""
    start = time.perf_counter()
    for i in range(n):
        client.set(f"key:{_RNG.randint(0, n - 1)}", f"value:{i}")
    return time.perf_counter() - start
