"""Run all verification tests."""

import sys
from pathlib import Path

# プロジェクトルートを sys.path に追加
sys.path.insert(0, str(Path(__file__).parent.parent))

import verify.sqlite_isolation as sqlite_test
import verify.redis_sharing as redis_test


def main() -> None:
    print()
    print("=" * 54)
    print("  SQLite in-memory — プロセス間共有の検証")
    print("=" * 54)
    sqlite_ok = sqlite_test.run()

    print()
    print("=" * 54)
    print("  Redis — プロセス間共有の検証")
    print("=" * 54)
    redis_ok = redis_test.run()

    print()
    print("=" * 54)
    print("  サマリー")
    print("=" * 54)
    print(f"  SQLite :memory: プロセス間共有 : {'なし ✓' if sqlite_ok else '予期しない結果'}")
    print(f"  Redis  プロセス間共有          : {'あり ✓' if redis_ok  else '予期しない結果'}")
    print()

    if not (sqlite_ok and redis_ok):
        sys.exit(1)


if __name__ == "__main__":
    main()
