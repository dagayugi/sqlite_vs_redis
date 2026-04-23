# ベンチマーク結果

## 実行環境

| 項目 | 内容 |
|---|---|
| OS | Ubuntu (Linux 6.x) |
| CPU | AMD / Intel (DeskMini Series) |
| Python | 3.12.13 |
| Redis | 7.0.15 |
| 計測日 | 2026-04-24 |

**パラメータ:** records=10,000 / clients=50 / ops/client=200

---

## 結果サマリー

### 単一クライアント

| テスト | SQLite :mem: | SQLite file | Redis | 最速 |
|---|---|---|---|---|
| Write (10,000件) | 7.3 ms / 1,365,120 ops/s | 10.8 ms / 921,994 ops/s | 70.0 ms / 142,781 ops/s | **:mem: (9.6x)** |
| Read (10,000件) | 15.7 ms / 636,124 ops/s | 35.8 ms / 279,108 ops/s | 49.9 ms / 200,421 ops/s | **:mem: (3.2x)** |
| Update (10,000件) | 26.2 ms / 381,920 ops/s | 10,823 ms / 924 ops/s | 366.7 ms / 27,271 ops/s | **:mem: (413x)** |
| Delete (10,000件) | 6.8 ms / 1,463,622 ops/s | 13.6 ms / 735,292 ops/s | 37.9 ms / 263,558 ops/s | **:mem: (5.6x)** |
| Random Read (10,000件) | 17.4 ms / 573,773 ops/s | 25.4 ms / 394,281 ops/s | 221.4 ms / 45,169 ops/s | **:mem: (12.7x)** |
| Random Write (10,000件) | 25.7 ms / 389,810 ops/s | 11,238 ms / 890 ops/s | 357.7 ms / 27,958 ops/s | **:mem: (438x)** |
| Counter Increment (1,000件) | 2.3 ms / 440,920 ops/s | 1,049.6 ms / 953 ops/s | 32.2 ms / 31,070 ops/s | **:mem: (463x)** |
| Prefix Scan (10プレフィックス) | 7.1 ms / 1,404 ops/s | 7.1 ms / 1,403 ops/s | 36.8 ms / 271 ops/s | **:mem: ≒ file (5.2x)** |
| TTL Write (1,000件) | 3.1 ms | 1,122 ms | 36.7 ms | **:mem:** |
| TTL Read (1,000件) | 1.8 ms | 3.9 ms | 32.3 ms | **:mem:** |

### Payload Size — Write

| サイズ | SQLite :mem: | SQLite file | Redis | 最速 |
|---|---|---|---|---|
| small (10 B) | 7.1 ms | 8.9 ms | 62.7 ms | **:mem:** |
| medium (1 KB) | 15.3 ms | 75.1 ms | 69.5 ms | **:mem:** |
| large (10 KB) | 53.3 ms | 377.6 ms | 146.9 ms | **:mem:** |

### Payload Size — Read

| サイズ | SQLite :mem: | SQLite file | Redis | 最速 |
|---|---|---|---|---|
| small (10 B) | 15.9 ms | 36.8 ms | 42.1 ms | **:mem:** |
| medium (1 KB) | 13.7 ms | 30.9 ms | 41.1 ms | **:mem:** |
| large (10 KB) | 69.6 ms | 104.5 ms | 153.2 ms | **:mem:** |

### Transaction — individual vs batched

| バックエンド | individual | batched | speedup |
|---|---|---|---|
| SQLite :mem: | 2.8 ms | 1.0 ms | **3.0x** |
| SQLite file | 1,137 ms | 2.1 ms | **532x** |
| Redis | 35.8 ms | 6.7 ms | **5.4x** |

### 複数クライアント（50クライアント × 200 ops = 10,000 ops）

| テスト | SQLite :mem: | SQLite file | Redis | 最速 |
|---|---|---|---|---|
| Concurrent Write | 102 ms / 97,693 ops/s | 11,260 ms / 888 ops/s | 882 ms / 11,339 ops/s | **:mem: (110x)** |
| Concurrent Read | 65 ms / 154,175 ops/s | 325 ms / 30,737 ops/s | 791 ms / 12,648 ops/s | **:mem: (12.2x)** |
| Concurrent Mixed | 94 ms / 106,797 ops/s | 5,754 ms / 1,738 ops/s | 847 ms / 11,811 ops/s | **:mem: (61.5x)** |

---

## 考察

### 1. SQLite :memory: が全項目で最速な理由

最大の要因は**プロセス間通信（IPC）コストのゼロ化**です。

```
SQLite :mem: → 同一プロセス内の関数呼び出し → メモリ直接アクセス
SQLite file  → 同一プロセス内の関数呼び出し → ディスクI/O（fsync）
Redis        → OS TCP/Unixソケット → Redis プロセス → レスポンス返却
```

Redis はローカルホストでも OS カーネルを経由するため、どんなに軽い操作でも通信コストが乗ります。SQLite :memory: はすべてが関数呼び出しで完結します。

### 2. SQLite file の書き込みが極端に遅い理由

Update・Random Write・Counter の書き込みが 1,000〜11,000ms になっているのは、**1操作ごとに `fsync`（ディスク同期）が走るため**です。

Transaction の結果がその証拠です:

```
SQLite file  individual: 1,137ms  →  batched: 2.1ms  (532x 改善)
```

1,000回のコミットを1回にまとめるだけで **532倍速くなります**。SQLite file で高速な書き込みが必要な場合は、必ずトランザクションをバッチにまとめることが必須です。

### 3. Prefix Scan では SQLite :mem: と file がほぼ同速

Prefix Scan は `SELECT ... WHERE key LIKE 'prefix%'` という読み取り専用操作のため、`fsync` が発生しません。その結果、:memory: と file でほぼ同じ 7.1ms となりました。**ファイルDBでも読み取り操作は十分に高速**であることを示しています。

### 4. Payload が大きくなると差が縮まる

large (10 KB) の Write では:
- SQLite :mem:  53 ms
- Redis         147 ms（通常より差が縮小）

データ転送量が増えるとメモリ内コピーのコストが Redis の通信コストに近づくため、相対的な差が小さくなります。

### 5. 並列 Read では SQLite :mem: の優位がさらに拡大する

単一クライアント Read と Concurrent Read でのスループット差を比較すると:

| | SQLite :mem: | Redis | 倍率 |
|---|---|---|---|
| 単一クライアント Read | 636,124 ops/s | 200,421 ops/s | **3.2x** |
| Concurrent Read (50クライアント) | 154,175 ops/s | 12,648 ops/s | **12.2x** |

並列になるほど Redis との差が **3.2x → 12.2x** と広がっています。原因は、50スレッドが同時にネットワーク往復を行うことでソケット通信のキューイング・コンテキストスイッチが積み重なるためです。SQLite :mem: はプロセス内操作のため、並列化してもこのオーバーヘッドが発生しません。

---

## 結論：どれを選ぶべきか

| ユースケース | 推奨 |
|---|---|
| 単一プロセス内の高速キャッシュ | **SQLite :memory:** |
| 単一プロセス内で永続化も必要 | **SQLite file** （書き込みはバッチ必須） |
| 複数プロセス・複数マシンでデータ共有 | **Redis** |
| Pub/Sub・キュー・ストリーム処理 | **Redis** |
| データ量がRAMを超える場合 | **SQLite file** または MongoDB |

> **このベンチマークが計測しているのは実質「IPCコストの差」です。**
> Redis の本来の強みはスケールアウト・多機能性・マルチプロセス共有にあり、
> 単一マシン上での純粋な速度勝負は Redis の得意領域ではありません。
