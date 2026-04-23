"""Prefix-based key scan benchmark.

SQLite : SELECT key, value FROM kv WHERE key LIKE 'prefix%'
Redis  : SCAN with MATCH 'prefix*' + MGET
"""

import time

from client.sqlite import SQLiteClient
from client.redis import RedisClient

N_PREFIXES = 10


def seed_and_run(
    sqlite_client: SQLiteClient,
    redis_client: RedisClient,
    n: int,
) -> tuple[float, float]:
    items = [
        (f"prefix{i % N_PREFIXES}:key:{i}", f"value:{i}")
        for i in range(n)
    ]
    sqlite_client.set_many(items)
    redis_client.set_many(items)

    s = time.perf_counter()
    for p in range(N_PREFIXES):
        sqlite_client.scan_prefix(f"prefix{p}")
    st = time.perf_counter() - s

    s = time.perf_counter()
    for p in range(N_PREFIXES):
        redis_client.scan_prefix(f"prefix{p}")
    rt = time.perf_counter() - s

    return st, rt
