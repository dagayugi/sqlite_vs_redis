"""Multi-client concurrent mixed read/write benchmark (50% read / 50% write)."""

import random
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import redis

from client.sqlite import SQLiteClient, SQLiteFileClient
from client.redis import RedisClient


def _seed_sqlite(conn, n_clients: int, n_ops: int) -> None:
    seeder = SQLiteClient(conn)
    seeder.set_many([
        (f"c{cid}:key:{i}", f"value:{i}")
        for cid in range(n_clients)
        for i in range(n_ops)
    ])


def _seed_redis(pool: redis.ConnectionPool, n_clients: int, n_ops: int) -> None:
    seeder = RedisClient(pool)
    seeder.set_many([
        (f"c{cid}:key:{i}", f"value:{i}")
        for cid in range(n_clients)
        for i in range(n_ops)
    ])


def _sqlite_worker(conn, client_id: int, n: int) -> float:
    client = SQLiteClient(conn)
    rng = random.Random(client_id)
    start = time.perf_counter()
    for i in range(n):
        key = f"c{client_id}:key:{rng.randint(0, n - 1)}"
        if i % 2 == 0:
            client.get(key)
        else:
            client.set(key, f"value:{i}")
    return time.perf_counter() - start


def _redis_worker(pool: redis.ConnectionPool, client_id: int, n: int) -> float:
    client = RedisClient(pool)
    rng = random.Random(client_id)
    start = time.perf_counter()
    for i in range(n):
        key = f"c{client_id}:key:{rng.randint(0, n - 1)}"
        if i % 2 == 0:
            client.get(key)
        else:
            client.set(key, f"value:{i}")
    return time.perf_counter() - start


def run_sqlite(conn, n_clients: int, n_ops: int) -> list[float]:
    """Seed data, spawn n_clients mixed read/write workers. Returns per-worker elapsed times."""
    _seed_sqlite(conn, n_clients, n_ops)
    with ThreadPoolExecutor(max_workers=n_clients) as ex:
        futures = [ex.submit(_sqlite_worker, conn, cid, n_ops) for cid in range(n_clients)]
        return [f.result() for f in as_completed(futures)]


def run_redis(pool: redis.ConnectionPool, n_clients: int, n_ops: int) -> list[float]:
    """Seed data, spawn n_clients mixed read/write workers. Returns per-worker elapsed times."""
    _seed_redis(pool, n_clients, n_ops)
    with ThreadPoolExecutor(max_workers=n_clients) as ex:
        futures = [ex.submit(_redis_worker, pool, cid, n_ops) for cid in range(n_clients)]
        return [f.result() for f in as_completed(futures)]


def _seed_sqlite_file(path: str, n_clients: int, n_ops: int) -> None:
    seeder = SQLiteFileClient(path)
    seeder.set_many([
        (f"c{cid}:key:{i}", f"value:{i}")
        for cid in range(n_clients)
        for i in range(n_ops)
    ])
    seeder.close()


def _sqlite_file_worker(path: str, client_id: int, n: int) -> float:
    client = SQLiteFileClient(path)
    rng = random.Random(client_id)
    start = time.perf_counter()
    for i in range(n):
        key = f"c{client_id}:key:{rng.randint(0, n - 1)}"
        if i % 2 == 0:
            client.get(key)
        else:
            client.set(key, f"value:{i}")
    elapsed = time.perf_counter() - start
    client.close()
    return elapsed


def run_sqlite_file(path: str, n_clients: int, n_ops: int) -> list[float]:
    """Seed data, spawn n_clients mixed read/write workers (file DB). Returns per-worker elapsed times."""
    _seed_sqlite_file(path, n_clients, n_ops)
    with ThreadPoolExecutor(max_workers=n_clients) as ex:
        futures = [ex.submit(_sqlite_file_worker, path, cid, n_ops) for cid in range(n_clients)]
        return [f.result() for f in as_completed(futures)]
