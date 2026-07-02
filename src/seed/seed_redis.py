import os
import time

from dotenv import load_dotenv

from src.db.redis_client import LEADERBOARD_KEY, get_client
from src.leaderboard.leaderboard import generate_players

load_dotenv()

BATCH_SIZE = 5000


def seed(player_count: int, seed_value: int) -> None:
    players = generate_players(player_count, seed=seed_value)

    client = get_client()
    client.flushdb()

    pipe = client.pipeline(transaction=False)
    for i, player in enumerate(players, start=1):
        pipe.zadd(LEADERBOARD_KEY, {player.username: player.score})
        if i % BATCH_SIZE == 0:
            pipe.execute()
    pipe.execute()


if __name__ == "__main__":
    count = int(os.getenv("PLAYER_COUNT", "100000"))
    rand_seed = int(os.getenv("RANDOM_SEED", "42"))

    start = time.perf_counter()
    seed(count, rand_seed)
    elapsed = time.perf_counter() - start
    print(f"Seeded {count} players into Redis in {elapsed:.2f}s")
