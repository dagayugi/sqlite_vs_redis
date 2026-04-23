# SQLite vs Redis: In-Memory Performance Benchmark

SQLite（インメモリ / ファイルDB）と Redis のパフォーマンスをさまざまなワークロードで比較するベンチマークプロジェクト。

## 検証対象

| バックエンド | 説明 |
|---|---|
| SQLite `:memory:` | プロセス内インメモリDB。ネットワーク通信ゼロ |
| SQLite file (WAL) | ファイルベースDB。WALモード有効、スレッドごとに独立した接続 |
| Redis | 別プロセスのインメモリDB。TCP/Unixソケット経由でアクセス |

検証結果は [RESULTS.md](RESULTS.md) を参照してください。

## 前提条件

- Python 3.12+
- [uv](https://docs.astral.sh/uv/)
- Redis サーバー

## インストール

```bash
uv sync
```

## 実行

```bash
# Redis を起動
redis-server

# ベンチマーク実行
uv run python main.py

# プロセス間共有の検証
uv run python verify/run.py
```

## 設定変更

`config.py` でパラメータを変更できます。

```python
@dataclass(frozen=True)
class Config:
    n_records: int = 10_000      # 単一クライアントの操作件数
    n_clients: int = 50          # 並列クライアント数
    n_ops_per_client: int = 200  # 各クライアントあたりの操作件数
    redis_host: str = "localhost"
    redis_port: int = 6379
```
