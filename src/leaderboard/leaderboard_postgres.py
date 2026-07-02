from src.leaderboard.leaderboard import Leaderboard


class PostgresLeaderboard(Leaderboard):
    def __init__(self, conn):
        self.conn = conn

    def top_n(self, n: int) -> list[tuple[str, int]]:
        with self.conn.cursor() as cur:
            cur.execute(
                "SELECT username, score FROM players ORDER BY score DESC LIMIT %s",
                (n,),
            )
            return cur.fetchall()

    def rank(self, username: str) -> int | None:
        with self.conn.cursor() as cur:
            cur.execute("SELECT score FROM players WHERE username = %s", (username,))
            row = cur.fetchone()
            if row is None:
                return None
            score = row[0]

            cur.execute(
                "SELECT COUNT(*) FROM players WHERE score > %s", (score,)
            )
            return cur.fetchone()[0] + 1

    def range_by_score(self, min_score: int, max_score: int) -> list[tuple[str, int]]:
        with self.conn.cursor() as cur:
            cur.execute(
                "SELECT username, score FROM players WHERE score BETWEEN %s AND %s",
                (min_score, max_score),
            )
            return cur.fetchall()

    def player_score(self, username: str) -> int | None:
        with self.conn.cursor() as cur:
            cur.execute("SELECT score FROM players WHERE username = %s", (username,))
            row = cur.fetchone()
            return row[0] if row else None
