"""Benchmark configuration."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Config:
    # 単一クライアントの操作件数
    n_records: int = 10_000

    # 並列クライアント数
    n_clients: int = 50

    # 各クライアントあたりの操作件数（並列テスト用）
    n_ops_per_client: int = 200

    # Redis 接続先
    redis_host: str = "localhost"
    redis_port: int = 6379


DEFAULT = Config()
