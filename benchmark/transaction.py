"""Transaction overhead benchmark.

Compares the cost of N individual commits vs a single batched transaction.

SQLite:
  - individual : N × (INSERT + COMMIT)
  - batched    : BEGIN + N × INSERT + COMMIT

Redis:
  - individual : N × SET  (one round-trip each)
  - batched    : MULTI + N × SET + EXEC  (one atomic transaction)
"""

import time

from client.sqlite import SQLiteClient
from client.redis import RedisClient


def run_sqlite_individual(client: SQLiteClient, n: int) -> float:
    start = time.perf_counter()
    for i in range(n):
        client.set_individual(f"key:{i}", f"value:{i}")
    return time.perf_counter() - start


def run_sqlite_batched(client: SQLiteClient, n: int) -> float:
    items = [(f"key:{i}", f"value:{i}") for i in range(n)]
    start = time.perf_counter()
    client.set_many_in_transaction(items)
    return time.perf_counter() - start


def run_redis_individual(client: RedisClient, n: int) -> float:
    start = time.perf_counter()
    for i in range(n):
        client.set_individual(f"key:{i}", f"value:{i}")
    return time.perf_counter() - start


def run_redis_batched(client: RedisClient, n: int) -> float:
    items = [(f"key:{i}", f"value:{i}") for i in range(n)]
    start = time.perf_counter()
    client.set_many_in_transaction(items)
    return time.perf_counter() - start
