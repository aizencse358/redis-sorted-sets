import os

import redis
from dotenv import load_dotenv

load_dotenv()

LEADERBOARD_KEY = "leaderboard"


def get_client() -> redis.Redis:
    return redis.Redis(
        host=os.getenv("REDIS_HOST", "localhost"),
        port=int(os.getenv("REDIS_PORT", "6379")),
        decode_responses=True,
    )
