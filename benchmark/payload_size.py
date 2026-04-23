"""Write/read benchmark across different payload sizes."""

import time

from client.sqlite import SQLiteClient
from client.redis import RedisClient

PAYLOAD_SIZES: dict[str, int] = {
    "small  (10 B)": 10,
    "medium (1 KB)": 1_024,
    "large  (10 KB)": 10_240,
}


def run_sqlite_write(client: SQLiteClient, n: int, value_size: int) -> float:
    value = "x" * value_size
    items = [(f"key:{i}", value) for i in range(n)]
    start = time.perf_counter()
    client.set_many(items)
    return time.perf_counter() - start


def run_redis_write(client: RedisClient, n: int, value_size: int) -> float:
    value = "x" * value_size
    items = [(f"key:{i}", value) for i in range(n)]
    start = time.perf_counter()
    client.set_many(items)
    return time.perf_counter() - start


def run_sqlite_read(client: SQLiteClient, n: int, value_size: int) -> float:
    value = "x" * value_size
    client.set_many([(f"key:{i}", value) for i in range(n)])
    keys = [f"key:{i}" for i in range(n)]
    start = time.perf_counter()
    client.get_many(keys)
    return time.perf_counter() - start


def run_redis_read(client: RedisClient, n: int, value_size: int) -> float:
    value = "x" * value_size
    client.set_many([(f"key:{i}", value) for i in range(n)])
    keys = [f"key:{i}" for i in range(n)]
    start = time.perf_counter()
    client.get_many(keys)
    return time.perf_counter() - start
