import os
import random
import statistics
import time

from dotenv import load_dotenv

from src.db.postgres import get_connection
from src.db.redis_client import get_client
from src.leaderboard.leaderboard_postgres import PostgresLeaderboard
from src.leaderboard.leaderboard_redis import RedisLeaderboard

load_dotenv()


def timed_runs(fn, iterations: int) -> dict:
    latencies = []
    for _ in range(iterations):
        start = time.perf_counter()
        fn()
        latencies.append((time.perf_counter() - start) * 1000)  # ms

    latencies.sort()
    return {
        "avg": statistics.mean(latencies),
        "min": latencies[0],
        "max": latencies[-1],
        "p95": latencies[int(len(latencies) * 0.95) - 1],
    }


def fetch_sample_usernames(pg_leaderboard: PostgresLeaderboard, sample_size: int) -> list[str]:
    with pg_leaderboard.conn.cursor() as cur:
        cur.execute(
            "SELECT username FROM players ORDER BY random() LIMIT %s", (sample_size,)
        )
        return [row[0] for row in cur.fetchall()]


def run_benchmark(iterations: int) -> None:
    pg_conn = get_connection()
    redis_client = get_client()

    pg_lb = PostgresLeaderboard(pg_conn)
    redis_lb = RedisLeaderboard(redis_client)

    sample_usernames = fetch_sample_usernames(pg_lb, iterations)

    scenarios = {
        "Top 10 players": {
            "pg": lambda: pg_lb.top_n(10),
            "redis": lambda: redis_lb.top_n(10),
        },
        "Player rank lookup": {
            "pg": lambda u=None: pg_lb.rank(u or random.choice(sample_usernames)),
            "redis": lambda u=None: redis_lb.rank(u or random.choice(sample_usernames)),
        },
        "Score range query": {
            "pg": lambda: pg_lb.range_by_score(*sorted(random.sample(range(0, 1_000_000), 2))),
            "redis": lambda: redis_lb.range_by_score(*sorted(random.sample(range(0, 1_000_000), 2))),
        },
        "Single player score": {
            "pg": lambda u=None: pg_lb.player_score(u or random.choice(sample_usernames)),
            "redis": lambda u=None: redis_lb.player_score(u or random.choice(sample_usernames)),
        },
    }

    header = f"{'Query':<22} {'Backend':<8} {'avg(ms)':>10} {'min(ms)':>10} {'max(ms)':>10} {'p95(ms)':>10}"
    print(header)
    print("-" * len(header))

    for name, fns in scenarios.items():
        pg_stats = timed_runs(fns["pg"], iterations)
        redis_stats = timed_runs(fns["redis"], iterations)

        print(
            f"{name:<22} {'Postgres':<8} {pg_stats['avg']:>10.4f} {pg_stats['min']:>10.4f} "
            f"{pg_stats['max']:>10.4f} {pg_stats['p95']:>10.4f}"
        )
        print(
            f"{'':<22} {'Redis':<8} {redis_stats['avg']:>10.4f} {redis_stats['min']:>10.4f} "
            f"{redis_stats['max']:>10.4f} {redis_stats['p95']:>10.4f}"
        )
        speedup = pg_stats["avg"] / redis_stats["avg"] if redis_stats["avg"] else float("inf")
        print(f"{'':<22} speedup (Postgres/Redis avg): {speedup:.1f}x")
        print()

    pg_conn.close()


if __name__ == "__main__":
    iterations = int(os.getenv("BENCHMARK_ITERATIONS", "1000"))
    run_benchmark(iterations)
