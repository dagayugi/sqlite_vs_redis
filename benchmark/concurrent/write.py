"""Multi-client concurrent write benchmark."""

import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import redis

from client.sqlite import SQLiteClient, SQLiteFileClient
from client.redis import RedisClient


def _sqlite_worker(conn, client_id: int, n: int) -> float:
    client = SQLiteClient(conn)
    start = time.perf_counter()
    for i in range(n):
        client.set(f"c{client_id}:key:{i}", f"value:{i}")
    return time.perf_counter() - start


def _redis_worker(pool: redis.ConnectionPool, client_id: int, n: int) -> float:
    client = RedisClient(pool)
    start = time.perf_counter()
    for i in range(n):
        client.set(f"c{client_id}:key:{i}", f"value:{i}")
    return time.perf_counter() - start


def run_sqlite(conn, n_clients: int, n_ops: int) -> list[float]:
    """Spawn n_clients threads each writing n_ops records. Returns per-worker elapsed times."""
    with ThreadPoolExecutor(max_workers=n_clients) as ex:
        futures = [ex.submit(_sqlite_worker, conn, cid, n_ops) for cid in range(n_clients)]
        return [f.result() for f in as_completed(futures)]


def run_redis(pool: redis.ConnectionPool, n_clients: int, n_ops: int) -> list[float]:
    """Spawn n_clients threads each writing n_ops records. Returns per-worker elapsed times."""
    with ThreadPoolExecutor(max_workers=n_clients) as ex:
        futures = [ex.submit(_redis_worker, pool, cid, n_ops) for cid in range(n_clients)]
        return [f.result() for f in as_completed(futures)]


def _sqlite_file_worker(path: str, client_id: int, n: int) -> float:
    client = SQLiteFileClient(path)
    start = time.perf_counter()
    for i in range(n):
        client.set(f"c{client_id}:key:{i}", f"value:{i}")
    elapsed = time.perf_counter() - start
    client.close()
    return elapsed


def run_sqlite_file(path: str, n_clients: int, n_ops: int) -> list[float]:
    """Spawn n_clients threads each writing n_ops records (file DB). Returns per-worker elapsed times."""
    with ThreadPoolExecutor(max_workers=n_clients) as ex:
        futures = [ex.submit(_sqlite_file_worker, path, cid, n_ops) for cid in range(n_clients)]
        return [f.result() for f in as_completed(futures)]
