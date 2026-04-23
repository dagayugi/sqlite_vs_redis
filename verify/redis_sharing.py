"""
Verify that Redis IS shared across processes.

流れ:
  Writer プロセス : Redis にデータを書き込む
  Reader プロセス : 別プロセスから同じキーを読む → 取得できる
"""

import multiprocessing as mp

import redis

from config import DEFAULT as cfg

KEY = "verify:shared_key"
VALUE = "written_by_writer"


def writer(ready: mp.Event, done: mp.Event) -> None:
    r = redis.Redis(host=cfg.redis_host, port=cfg.redis_port, decode_responses=True)
    r.set(KEY, VALUE)
    print(f"  [Writer] Redis に書き込み完了: {KEY!r} = {VALUE!r}")
    ready.set()   # Reader に「書き込み完了」を通知
    done.wait()   # Reader が読み終わるまで待つ
    r.delete(KEY)


def reader(ready: mp.Event, done: mp.Event, result: mp.Queue) -> None:
    ready.wait()  # Writer の書き込み完了を待つ
    r = redis.Redis(host=cfg.redis_host, port=cfg.redis_port, decode_responses=True)
    value = r.get(KEY)
    print(f"  [Reader] Redis から読み取り: {KEY!r} = {value!r}")
    result.put(value)
    done.set()


def run() -> bool:
    """
    Returns True if sharing is confirmed (reader got VALUE).
    """
    r = redis.Redis(host=cfg.redis_host, port=cfg.redis_port, decode_responses=True)
    try:
        r.ping()
    except redis.ConnectionError:
        print(f"  [ERROR] Redis に接続できません ({cfg.redis_host}:{cfg.redis_port})")
        return False

    ready = mp.Event()
    done = mp.Event()
    result: mp.Queue = mp.Queue()

    w = mp.Process(target=writer, args=(ready, done))
    rd = mp.Process(target=reader, args=(ready, done, result))

    w.start()
    rd.start()
    w.join()
    rd.join()

    value = result.get()
    shared = value == VALUE

    print()
    if shared:
        print(f"  結果: Reader は {value!r} を取得 → Redis はプロセス間で共有される ✓")
    else:
        print(f"  結果: Reader は {value!r} を取得 → 共有されていない（予期しない結果）")

    return shared


if __name__ == "__main__":
    print("=" * 54)
    print("  Redis — プロセス間共有の検証")
    print("=" * 54)
    run()
