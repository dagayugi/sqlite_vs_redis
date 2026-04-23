"""Benchmark result formatting and printing."""

import statistics

LABELS = ["SQLite :mem:", "SQLite file", "Redis      "]


def _ops_sec(elapsed: float, ops: int) -> str:
    return f"{ops / elapsed:>10,.0f} ops/sec"


def _ms(elapsed: float) -> str:
    return f"{elapsed * 1000:8.1f} ms"


def print_header(title: str) -> None:
    print(f"\n{'─' * 66}")
    print(f"  {title}")
    print(f"{'─' * 66}")


def report_single(label: str, elapsed: float, n: int) -> None:
    print(f"  {label:<14}: {_ms(elapsed)}  {_ops_sec(elapsed, n)}")


def report_three(times: tuple[float, float, float], n: int) -> None:
    """Print results for (SQLite :mem:, SQLite file, Redis) and show ranking."""
    for label, t in zip(LABELS, times):
        report_single(label, t, n)
    fastest_idx = times.index(min(times))
    slowest_idx = times.index(max(times))
    ratio = times[slowest_idx] / times[fastest_idx]
    print(f"  → {LABELS[fastest_idx].strip()} が最速  "
          f"(最遅の {LABELS[slowest_idx].strip()} より {ratio:.1f}x 速い)")


def report_concurrent_three(
    times_mem: list[float],
    times_file: list[float],
    times_redis: list[float],
    total_ops: int,
) -> None:
    for label, times in zip(LABELS, (times_mem, times_file, times_redis)):
        wall = max(times)
        avg = statistics.mean(times)
        print(
            f"  {label:<14}: wall={_ms(wall)}  "
            f"avg/client={_ms(avg)}  {_ops_sec(wall, total_ops)}"
        )
    walls = (max(times_mem), max(times_file), max(times_redis))
    fastest_idx = walls.index(min(walls))
    slowest_idx = walls.index(max(walls))
    ratio = walls[slowest_idx] / walls[fastest_idx]
    print(f"  → {LABELS[fastest_idx].strip()} が最速  "
          f"(最遅の {LABELS[slowest_idx].strip()} より {ratio:.1f}x 速い)")
