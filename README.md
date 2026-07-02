# redis-sorted-sets

An educational benchmark comparing **Redis Sorted Sets** against **PostgreSQL** for
leaderboard-style queries: top-N, rank lookup, score-range queries, and single-record
score lookup.

## Why this exists

Sorted sets are Redis's purpose-built structure for "ranked" data — leaderboards, priority
queues, rate-limit windows. This repo makes the performance case concrete by running the
same queries, on the same data, against both a relational store and Redis, and measuring
the difference.

## How Redis Sorted Sets work internally

A sorted set (`ZSET`) is backed by two structures, kept in sync on every write:

- **Skip list** — an ordered, multi-level linked list that keeps members sorted by score.
  Enables `O(log n)` ordered operations: rank lookup, range queries, top-N.
- **Hash table** — a direct member → score mapping. Enables `O(1)` score lookup by member
  (`ZSCORE`), independent of ordering.

This dual structure is why a ZSET can answer "give me the top 10" and "what's Alice's
score" with very different but both very fast complexity classes, without scanning the
whole set for either. See [`docs/commands.md`](docs/commands.md) for the full command
reference and complexity table.

## Why the benchmark is fair

- **Identical dataset** — the same 100k generated players (username + score) are loaded
  into both stores from a single deterministic generator (`src/leaderboard/leaderboard.py:generate_players`),
  seeded with `RANDOM_SEED` so runs are reproducible.
- **Postgres isn't crippled** — the `players` table has a b-tree index on `score`, which is
  what a real application would have for this access pattern. This isn't a naive
  full-scan baseline.
- **Same query shapes** — each backend answers the same four questions (top 10, rank of a
  player, players within a score range, a single player's score), not different proxies
  for the same idea.
- **Warm, direct connections** — the benchmark reuses a single open connection/client per
  backend across all iterations, so we're measuring query execution, not connection
  setup.
- **Randomized realistic inputs** — rank/score lookups pick a random existing username
  per iteration (not the same one 1000 times), and range queries pick a random score
  band, so results reflect typical access patterns rather than a single cached case.

## Project structure

```
redis-sorted-sets/
├── README.md
├── docs/commands.md          # Redis ZSET command reference + Postgres equivalents
├── docker-compose.yml        # redis, postgres, app services
├── .env.example
├── requirements.txt
└── src/
    ├── db/postgres.py        # Postgres connection + schema
    ├── db/redis_client.py    # Redis connection
    ├── leaderboard/
    │   ├── leaderboard.py             # shared interface + player generator
    │   ├── leaderboard_postgres.py
    │   └── leaderboard_redis.py
    ├── seed/
    │   ├── seed_postgres.py  # bulk insert 100k players via execute_batch
    │   └── seed_redis.py     # pipelined ZADD of 100k players
    └── benchmark/
        └── compare.py        # runs all 4 query types x 1000 iterations, reports stats
```

## Setup

1. Copy the env file and adjust if needed:

   ```bash
   cp .env.example .env
   ```

2. Start Redis and Postgres:

   ```bash
   docker compose up -d redis postgres
   ```

3. Install dependencies locally (or exec into the `app` container):

   ```bash
   pip install -r requirements.txt
   ```

## Seeding data

Seed both stores with the same 100k players:

```bash
python -m src.seed.seed_postgres
python -m src.seed.seed_redis
```

Both read `PLAYER_COUNT` and `RANDOM_SEED` from `.env` (defaults: 100000 / 42), so re-running
regenerates the identical dataset.

## Running the benchmark

```bash
python -m src.benchmark.compare
```

This runs each of the following scenarios `BENCHMARK_ITERATIONS` times (default 1000)
against both backends and reports avg / min / max / p95 latency in milliseconds, plus a
Postgres-vs-Redis speedup factor:

- **Top 10 players**
- **Player rank lookup**
- **Score range query**
- **Single player score**

Sample output shape:

```
Query                  Backend     avg(ms)    min(ms)    max(ms)    p95(ms)
------------------------------------------------------------------------
Top 10 players         Postgres     X.XXXX     X.XXXX     X.XXXX     X.XXXX
                       Redis        X.XXXX     X.XXXX     X.XXXX     X.XXXX
                       speedup (Postgres/Redis avg): N.Nx
...
```
