# Implementation Plan — redis-sorted-sets

Educational repo benchmarking Redis Sorted Sets vs PostgreSQL for leaderboard-style queries.

## 1. Repository layout

```
redis-sorted-sets/
├── README.md
├── docs/
│   └── commands.md
├── docker-compose.yml
├── .env.example
├── requirements.txt
└── src/
    ├── db/
    │   ├── postgres.py
    │   └── redis_client.py
    ├── leaderboard/
    │   ├── leaderboard.py            # shared interface / data model
    │   ├── leaderboard_postgres.py
    │   └── leaderboard_redis.py
    ├── seed/
    │   ├── seed_postgres.py
    │   └── seed_redis.py
    └── benchmark/
        └── compare.py
```

## 2. Infra (docker-compose.yml, .env.example)

- Services: `redis:7-alpine`, `postgres:16-alpine`, `app` (python:3.12-slim, mounts `src/`, runs benchmark on demand rather than as a long-lived process).
- Postgres env: `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` sourced from `.env`.
- Redis: no auth for local dev, exposed on default port.
- `.env.example` documents `POSTGRES_HOST/PORT/USER/PASSWORD/DB`, `REDIS_HOST/PORT`.
- Named volume for postgres data so re-runs don't require reseeding unless volume is dropped.

## 3. Data model

- Single logical entity: `players` — `id`, `username`, `score` (int).
- Postgres: table `players(id SERIAL PK, username TEXT, score INT)` + a **btree index on `score`** (this is the crux of the "fair comparison" — Postgres gets an index it would realistically have).
- Redis: one ZSET `leaderboard`, member = username (or `player:{id}`), score = score.

## 4. src/db — connection helpers

- `postgres.py`: reads env via `python-dotenv`, exposes `get_connection()` (psycopg2) and a `create_schema()` to create table + index idempotently.
- `redis_client.py`: reads env, exposes `get_client()` (redis-py, `decode_responses=True`).

## 5. src/seed — data generation (100k players)

- `seed_postgres.py`: generate `(username, score)` tuples with Faker, insert via `psycopg2.extras.execute_batch` in chunks (e.g. 5k/batch) for speed; truncate table first for idempotency.
- `seed_redis.py`: reuse the same generated dataset (share a `generate_players()` helper, probably in `leaderboard/leaderboard.py` or a small `seed/common.py`) so **both stores hold identical data** — important for fair benchmarking. Use a Redis pipeline batching ZADD calls (e.g. 5k/batch), `FLUSHDB` first for idempotency.
- Fixed random seed for Faker/random so runs are reproducible.

## 6. src/leaderboard — query implementations

Both classes implement the same four operations so `compare.py` can treat them uniformly:

- `leaderboard.py`: abstract base / interface (`top_n`, `rank`, `range_by_score`, `player_score`) — either an ABC or a simple protocol, plus the shared `generate_players(n)` helper used by both seeders.
- `leaderboard_postgres.py`:
  - top 10 → `ORDER BY score DESC LIMIT 10`
  - rank lookup → `SELECT COUNT(*) FROM players WHERE score > (SELECT score FROM players WHERE username = %s)` (+1)
  - score range → `WHERE score BETWEEN %s AND %s`
  - single score → `SELECT score WHERE username = %s`
- `leaderboard_redis.py`:
  - top 10 → `ZREVRANGE leaderboard 0 9 WITHSCORES`
  - rank lookup → `ZREVRANK leaderboard member`
  - score range → `ZRANGEBYSCORE leaderboard min max`
  - single score → `ZSCORE leaderboard member`

## 7. src/benchmark/compare.py

- For each of the 4 query types: run 1000 iterations against Postgres and against Redis, using randomized realistic inputs per iteration (random existing username for rank/score lookups, random score band for range queries) so caching effects are comparable.
- Measure per-call latency (`time.perf_counter`), compute avg/min/max/p95 (via `statistics` or manual percentile calc).
- Print a comparison table with a speedup factor (Postgres avg / Redis avg) per query type.
- CLI entry point (`if __name__ == "__main__":`), runnable as `python -m src.benchmark.compare`.

## 8. requirements.txt

```
psycopg2-binary
redis
faker
python-dotenv
```

## 9. docs/commands.md

Reference sheet for the Redis sorted set commands actually used (ZADD, ZSCORE, ZRANK/ZREVRANK, ZRANGE/ZREVRANGE, ZRANGEBYSCORE), each with a Postgres-equivalent note.

## 10. README.md

- What this repo demonstrates and why it exists.
- Redis sorted set internals: skip list (O(log n) ordered ops) + hash table (O(1) member→score lookup) — how ZADD/ZRANK/ZSCORE map to this dual structure.
- Why the benchmark is fair: identical dataset size/content in both stores, Postgres gets an index on `score` (not a crippled baseline), same query shapes, same iteration count, warm connections (not measuring connection setup).
- Setup & run instructions: `docker compose up -d`, seed both stores, run benchmark, sample output table.

## Build order

1. `docker-compose.yml` + `.env.example`
2. `src/db/postgres.py`, `src/db/redis_client.py`
3. `src/leaderboard/leaderboard.py` (shared player generator + interface)
4. `src/seed/seed_postgres.py`, `src/seed/seed_redis.py`
5. `src/leaderboard/leaderboard_postgres.py`, `src/leaderboard/leaderboard_redis.py`
6. `src/benchmark/compare.py`
7. `requirements.txt`
8. `docs/commands.md`
9. `README.md`
10. Smoke test: `docker compose up -d`, seed, run benchmark, verify sane output.
