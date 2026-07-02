import os
import time

from dotenv import load_dotenv
from psycopg2.extras import execute_batch

from src.db.postgres import create_schema, get_connection
from src.leaderboard.leaderboard import generate_players

load_dotenv()

BATCH_SIZE = 5000


def seed(player_count: int, seed_value: int) -> None:
    players = generate_players(player_count, seed=seed_value)

    conn = get_connection()
    try:
        create_schema(conn)
        with conn.cursor() as cur:
            cur.execute("TRUNCATE TABLE players RESTART IDENTITY;")
        conn.commit()

        with conn.cursor() as cur:
            rows = [(p.username, p.score) for p in players]
            execute_batch(
                cur,
                "INSERT INTO players (username, score) VALUES (%s, %s)",
                rows,
                page_size=BATCH_SIZE,
            )
        conn.commit()
    finally:
        conn.close()


if __name__ == "__main__":
    count = int(os.getenv("PLAYER_COUNT", "100000"))
    rand_seed = int(os.getenv("RANDOM_SEED", "42"))

    start = time.perf_counter()
    seed(count, rand_seed)
    elapsed = time.perf_counter() - start
    print(f"Seeded {count} players into Postgres in {elapsed:.2f}s")
