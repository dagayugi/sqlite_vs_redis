"""
Verify that SQLite in-memory DB is NOT shared across processes.

流れ:
  Writer プロセス : :memory: DB にデータを書き込む
  Reader プロセス : 別の :memory: DB を開いて同じキーを読もうとする → 取得できない
"""

import multiprocessing as mp
import sqlite3


KEY = "shared_key"
VALUE = "written_by_writer"


def writer(ready: mp.Event, done: mp.Event) -> None:
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE kv (key TEXT PRIMARY KEY, value TEXT)")
    conn.execute("INSERT INTO kv VALUES (?, ?)", (KEY, VALUE))
    conn.commit()
    print(f"  [Writer] :memory: DB に書き込み完了: {KEY!r} = {VALUE!r}")
    ready.set()   # Reader に「書き込み完了」を通知
    done.wait()   # Reader が読み終わるまで DB を保持
    conn.close()


def reader(ready: mp.Event, done: mp.Event, result: mp.Queue) -> None:
    ready.wait()  # Writer の書き込み完了を待つ
    conn = sqlite3.connect(":memory:")  # 新しいプロセスで開く = 空のDB
    try:
        row = conn.execute(
            "SELECT value FROM kv WHERE key = ?", (KEY,)
        ).fetchone()
        value = row[0] if row else None
        print(f"  [Reader] :memory: DB から読み取り: {KEY!r} = {value!r}")
    except sqlite3.OperationalError:
        # テーブル自体が存在しない = Writer のDBとは完全に別のDB
        value = None
        print(f"  [Reader] :memory: DB にテーブルが存在しない（Writer のDBとは完全に別のDBのため）")
    result.put(value)
    conn.close()
    done.set()


def run() -> bool:
    """
    Returns True if isolation is confirmed (reader got None).
    """
    ready = mp.Event()
    done = mp.Event()
    result: mp.Queue = mp.Queue()

    w = mp.Process(target=writer, args=(ready, done))
    r = mp.Process(target=reader, args=(ready, done, result))

    w.start()
    r.start()
    w.join()
    r.join()

    value = result.get()
    isolated = value is None

    print()
    if isolated:
        print("  結果: Reader は None を取得 → SQLite :memory: はプロセス間で共有されない ✓")
    else:
        print(f"  結果: Reader は {value!r} を取得 → 共有されている（予期しない結果）")

    return isolated


if __name__ == "__main__":
    print("=" * 54)
    print("  SQLite in-memory — プロセス間共有の検証")
    print("=" * 54)
    run()
