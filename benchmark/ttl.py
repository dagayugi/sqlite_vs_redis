"""TTL (key expiry) benchmark.

SQLite : kv_ttl テーブルに expires_at カラムを持たせ、
         SELECT 時に AND expires_at > current_time で有効なキーのみ返す。
Redis  : SET key value EX seconds
"""

import time

from client.sqlite import SQLiteClient
from client.redis import RedisClient

TTL_SECONDS = 60


def run_sqlite_write(client: SQLiteClient, n: int) -> float:
    start = time.perf_counter()
    for i in range(n):
        client.set_with_ttl(f"key:{i}", f"value:{i}", TTL_SECONDS)
    return time.perf_counter() - start


def run_redis_write(client: RedisClient, n: int) -> float:
    start = time.perf_counter()
    for i in range(n):
        client.set_with_ttl(f"key:{i}", f"value:{i}", TTL_SECONDS)
    return time.perf_counter() - start


def run_sqlite_read(client: SQLiteClient, n: int) -> float:
    start = time.perf_counter()
    for i in range(n):
        client.get_ttl(f"key:{i}")
    return time.perf_counter() - start


def run_redis_read(client: RedisClient, n: int) -> float:
    start = time.perf_counter()
    for i in range(n):
        client.get_ttl(f"key:{i}")
    return time.perf_counter() - start
