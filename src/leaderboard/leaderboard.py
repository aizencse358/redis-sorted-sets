import random
from abc import ABC, abstractmethod
from dataclasses import dataclass

from faker import Faker


@dataclass(frozen=True)
class Player:
    username: str
    score: int


def generate_players(count: int, seed: int = 42) -> list[Player]:
    """Deterministically generate `count` unique-username players with random scores."""
    Faker.seed(seed)
    random.seed(seed)
    fake = Faker()

    usernames: set[str] = set()
    while len(usernames) < count:
        usernames.add(fake.user_name())

    return [Player(username=u, score=random.randint(0, 1_000_000)) for u in usernames]


class Leaderboard(ABC):
    """Common interface implemented by both the Postgres and Redis backends."""

    @abstractmethod
    def top_n(self, n: int) -> list[tuple[str, int]]:
        """Return the top `n` (username, score) pairs, highest score first."""

    @abstractmethod
    def rank(self, username: str) -> int | None:
        """Return the 1-based rank of `username` (highest score = rank 1), or None if absent."""

    @abstractmethod
    def range_by_score(self, min_score: int, max_score: int) -> list[tuple[str, int]]:
        """Return (username, score) pairs with min_score <= score <= max_score."""

    @abstractmethod
    def player_score(self, username: str) -> int | None:
        """Return the score for `username`, or None if absent."""
