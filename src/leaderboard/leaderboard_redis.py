from src.db.redis_client import LEADERBOARD_KEY
from src.leaderboard.leaderboard import Leaderboard


class RedisLeaderboard(Leaderboard):
    def __init__(self, client):
        self.client = client

    def top_n(self, n: int) -> list[tuple[str, int]]:
        results = self.client.zrevrange(LEADERBOARD_KEY, 0, n - 1, withscores=True)
        return [(member, int(score)) for member, score in results]

    def rank(self, username: str) -> int | None:
        rank = self.client.zrevrank(LEADERBOARD_KEY, username)
        return rank + 1 if rank is not None else None

    def range_by_score(self, min_score: int, max_score: int) -> list[tuple[str, int]]:
        results = self.client.zrangebyscore(
            LEADERBOARD_KEY, min_score, max_score, withscores=True
        )
        return [(member, int(score)) for member, score in results]

    def player_score(self, username: str) -> int | None:
        score = self.client.zscore(LEADERBOARD_KEY, username)
        return int(score) if score is not None else None
