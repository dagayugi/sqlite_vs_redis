"""Benchmark entry point — SQLite :memory: vs SQLite file (WAL) vs Redis."""

import redis as redis_lib

from config import DEFAULT as cfg
from server.sqlite import SQLiteServer, SQLiteFileServer
from server.redis import RedisServer
from client.sqlite import SQLiteClient, SQLiteFileClient
from client.redis import RedisClient
import benchmark.write as bench_write
import benchmark.read as bench_read
import benchmark.update as bench_update
import benchmark.delete as bench_delete
import benchmark.random_read as bench_random_read
import benchmark.random_write as bench_random_write
import benchmark.payload_size as bench_payload_size
import benchmark.counter as bench_counter
import benchmark.transaction as bench_transaction
import benchmark.prefix_scan as bench_prefix_scan
import benchmark.ttl as bench_ttl
import benchmark.concurrent.write as bench_concurrent_write
import benchmark.concurrent.read as bench_concurrent_read
import benchmark.concurrent.mixed as bench_concurrent_mixed
from benchmark.reporter import (
    print_header,
    report_three,
    report_concurrent_three,
)


def main() -> None:
    redis_server = RedisServer(cfg)
    try:
        redis_server.start()
    except redis_lib.ConnectionError:
        print(f"[ERROR] Redis に接続できません ({cfg.redis_host}:{cfg.redis_port})")
        print("        redis-server を起動してから再実行してください。")
        return

    sqlite_mem = SQLiteServer()
    sqlite_file = SQLiteFileServer()
    sqlite_mem.start()
    sqlite_file.start()

    n = cfg.n_records
    nc = cfg.n_clients
    nop = cfg.n_ops_per_client
    total = nc * nop

    def flush_all() -> None:
        sqlite_mem.flush()
        sqlite_file.flush()
        redis_server.flush()

    def mem_client() -> SQLiteClient:
        return SQLiteClient(sqlite_mem.connection)

    def file_client() -> SQLiteFileClient:
        return SQLiteFileClient(sqlite_file.path)

    def redis_client() -> RedisClient:
        return RedisClient(redis_server.pool)

    print(f"\n{'=' * 66}")
    print("  SQLite :memory: vs SQLite file (WAL) vs Redis  ベンチマーク")
    print(f"  records={n:,}  clients={nc}  ops/client={nop}")
    print(f"{'=' * 66}")

    try:
        # ── Write（単一） ─────────────────────────────────────────────
        print_header(f"Write — 単一クライアント ({n:,} 件)")
        flush_all()
        sm = bench_write.run_sqlite(mem_client(), n)
        sf = bench_write.run_sqlite(file_client(), n)
        rw = bench_write.run_redis(redis_client(), n)
        report_three((sm, sf, rw), n)

        # ── Read（単一） ──────────────────────────────────────────────
        print_header(f"Read — 単一クライアント ({n:,} 件)")
        flush_all()
        sm = bench_read.run_sqlite(mem_client(), n)
        flush_all()
        sf = bench_read.run_sqlite(file_client(), n)
        flush_all()
        rr = bench_read.run_redis(redis_client(), n)
        report_three((sm, sf, rr), n)

        # ── Update ────────────────────────────────────────────────────
        print_header(f"Update — 単一クライアント ({n:,} 件, 既存キー上書き)")
        flush_all()
        fc = file_client()
        sm, _ = bench_update.seed_and_run(mem_client(), redis_client(), n)
        flush_all()
        sf, rw = bench_update.seed_and_run(fc, redis_client(), n)
        report_three((sm, sf, rw), n)

        # ── Delete ────────────────────────────────────────────────────
        print_header(f"Delete — 単一クライアント ({n:,} 件)")
        flush_all()
        sm, _ = bench_delete.seed_and_run(mem_client(), redis_client(), n)
        flush_all()
        sf, rw = bench_delete.seed_and_run(file_client(), redis_client(), n)
        report_three((sm, sf, rw), n)

        # ── Random Read ───────────────────────────────────────────────
        print_header(f"Random Read — 単一クライアント ({n:,} 件)")
        flush_all()
        sm, _ = bench_random_read.seed_and_run(mem_client(), redis_client(), n)
        flush_all()
        sf, rr = bench_random_read.seed_and_run(file_client(), redis_client(), n)
        report_three((sm, sf, rr), n)

        # ── Random Write ──────────────────────────────────────────────
        print_header(f"Random Write — 単一クライアント ({n:,} 件)")
        flush_all()
        sm = bench_random_write.run_sqlite(mem_client(), n)
        sf = bench_random_write.run_sqlite(file_client(), n)
        rw = bench_random_write.run_redis(redis_client(), n)
        report_three((sm, sf, rw), n)

        # ── Payload Size ──────────────────────────────────────────────
        print_header(f"Payload Size — Write/Read ({n:,} 件)")
        for label, size in bench_payload_size.PAYLOAD_SIZES.items():
            flush_all()
            spw = bench_payload_size.run_sqlite_write(mem_client(), n, size)
            sfw = bench_payload_size.run_sqlite_write(file_client(), n, size)
            rpw = bench_payload_size.run_redis_write(redis_client(), n, size)
            flush_all()
            spr = bench_payload_size.run_sqlite_read(mem_client(), n, size)
            sfr = bench_payload_size.run_sqlite_read(file_client(), n, size)
            rpr = bench_payload_size.run_redis_read(redis_client(), n, size)
            times_w = (spw, sfw, rpw)
            times_r = (spr, sfr, rpr)
            wi = times_w.index(min(times_w))
            ri = times_r.index(min(times_r))
            labels = ["SQLite :mem:", "SQLite file", "Redis"]
            print(f"  [{label}]")
            print(f"    Write  :mem:={spw*1000:.1f}ms  file={sfw*1000:.1f}ms  "
                  f"redis={rpw*1000:.1f}ms  → {labels[wi]} 最速")
            print(f"    Read   :mem:={spr*1000:.1f}ms  file={sfr*1000:.1f}ms  "
                  f"redis={rpr*1000:.1f}ms  → {labels[ri]} 最速")

        # ── Counter Increment ─────────────────────────────────────────
        n_counter = min(n, 1_000)
        print_header(f"Counter Increment — 単一カウンター ({n_counter:,} 回)")
        flush_all()
        sm = bench_counter.run_sqlite(mem_client(), n_counter)
        sf = bench_counter.run_sqlite(file_client(), n_counter)
        rc = bench_counter.run_redis(redis_client(), n_counter)
        report_three((sm, sf, rc), n_counter)

        # ── Transaction ───────────────────────────────────────────────
        n_tx = min(n, 1_000)
        print_header(f"Transaction — individual vs batched ({n_tx:,} 件)")
        flush_all()
        sti = bench_transaction.run_sqlite_individual(mem_client(), n_tx)
        stb = bench_transaction.run_sqlite_batched(mem_client(), n_tx)
        sfi = bench_transaction.run_sqlite_individual(file_client(), n_tx)
        sfb = bench_transaction.run_sqlite_batched(file_client(), n_tx)
        rti = bench_transaction.run_redis_individual(redis_client(), n_tx)
        rtb = bench_transaction.run_redis_batched(redis_client(), n_tx)
        print(f"  {'':14}  {'individual':>12}   {'batched':>12}   speedup")
        print(f"  {'SQLite :mem:':<14}  {sti*1000:>10.1f}ms   {stb*1000:>10.1f}ms   {sti/stb:.1f}x")
        print(f"  {'SQLite file':<14}  {sfi*1000:>10.1f}ms   {sfb*1000:>10.1f}ms   {sfi/sfb:.1f}x")
        print(f"  {'Redis':<14}  {rti*1000:>10.1f}ms   {rtb*1000:>10.1f}ms   {rti/rtb:.1f}x")

        # ── Prefix Scan ───────────────────────────────────────────────
        print_header(f"Prefix Scan — {bench_prefix_scan.N_PREFIXES} プレフィックス ({n:,} 件)")
        flush_all()
        sm, _ = bench_prefix_scan.seed_and_run(mem_client(), redis_client(), n)
        flush_all()
        sf, rps = bench_prefix_scan.seed_and_run(file_client(), redis_client(), n)
        report_three((sm, sf, rps), bench_prefix_scan.N_PREFIXES)

        # ── TTL ───────────────────────────────────────────────────────
        n_ttl = min(n, 1_000)
        print_header(f"TTL — Write/Read ({n_ttl:,} 件, TTL={bench_ttl.TTL_SECONDS}s)")
        flush_all()
        stw = bench_ttl.run_sqlite_write(mem_client(), n_ttl)
        sfw = bench_ttl.run_sqlite_write(file_client(), n_ttl)
        rtw = bench_ttl.run_redis_write(redis_client(), n_ttl)
        str_ = bench_ttl.run_sqlite_read(mem_client(), n_ttl)
        sfr = bench_ttl.run_sqlite_read(file_client(), n_ttl)
        rtr = bench_ttl.run_redis_read(redis_client(), n_ttl)
        times_w = (stw, sfw, rtw)
        times_r = (str_, sfr, rtr)
        labels = ["SQLite :mem:", "SQLite file", "Redis"]
        wi = times_w.index(min(times_w))
        ri = times_r.index(min(times_r))
        print(f"  Write  :mem:={stw*1000:.1f}ms  file={sfw*1000:.1f}ms  "
              f"redis={rtw*1000:.1f}ms  → {labels[wi]} 最速")
        print(f"  Read   :mem:={str_*1000:.1f}ms  file={sfr*1000:.1f}ms  "
              f"redis={rtr*1000:.1f}ms  → {labels[ri]} 最速")

        # ── Concurrent Write ──────────────────────────────────────────
        print_header(f"Concurrent Write — {nc} クライアント × {nop} ops ({total:,} ops)")
        flush_all()
        scw = bench_concurrent_write.run_sqlite(sqlite_mem.connection, nc, nop)
        sfw = bench_concurrent_write.run_sqlite_file(sqlite_file.path, nc, nop)
        rcw = bench_concurrent_write.run_redis(redis_server.pool, nc, nop)
        report_concurrent_three(scw, sfw, rcw, total)

        # ── Concurrent Read ───────────────────────────────────────────
        print_header(f"Concurrent Read — {nc} クライアント × {nop} ops ({total:,} ops)")
        flush_all()
        scr = bench_concurrent_read.run_sqlite(sqlite_mem.connection, nc, nop)
        flush_all()
        sfr = bench_concurrent_read.run_sqlite_file(sqlite_file.path, nc, nop)
        flush_all()
        rcr = bench_concurrent_read.run_redis(redis_server.pool, nc, nop)
        report_concurrent_three(scr, sfr, rcr, total)

        # ── Concurrent Mixed ──────────────────────────────────────────
        print_header(
            f"Concurrent Mixed (Read 50% / Write 50%) — "
            f"{nc} クライアント × {nop} ops ({total:,} ops)"
        )
        flush_all()
        scm = bench_concurrent_mixed.run_sqlite(sqlite_mem.connection, nc, nop)
        sfm = bench_concurrent_mixed.run_sqlite_file(sqlite_file.path, nc, nop)
        rcm = bench_concurrent_mixed.run_redis(redis_server.pool, nc, nop)
        report_concurrent_three(scm, sfm, rcm, total)

    finally:
        sqlite_mem.stop()
        sqlite_file.stop()
        redis_server.stop()

    print(f"\n{'=' * 66}\n")


if __name__ == "__main__":
    main()
