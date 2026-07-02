# Redis Sorted Set Commands Reference

Commands used in this project, with their Postgres equivalents.

| Redis command | Complexity | What it does | Postgres equivalent |
|---|---|---|---|
| `ZADD key score member` | O(log n) | Insert/update a member with a score | `INSERT ... ON CONFLICT ... UPDATE` |
| `ZSCORE key member` | O(1) | Get the score for a member | `SELECT score WHERE username = ?` |
| `ZRANK key member` / `ZREVRANK key member` | O(log n) | Get the rank of a member (ascending / descending) | `SELECT COUNT(*) WHERE score > (...)` |
| `ZRANGE key start stop` / `ZREVRANGE key start stop` | O(log n + m) | Get members by index range (ascending / descending) | `ORDER BY score LIMIT/OFFSET` |
| `ZRANGEBYSCORE key min max` | O(log n + m) | Get members with score in `[min, max]` | `WHERE score BETWEEN ? AND ?` |
| `FLUSHDB` | O(n) | Clear the current database | `TRUNCATE TABLE` |

Where `n` is the number of elements in the sorted set and `m` is the number of elements returned.

## Why these complexities hold

A Redis sorted set is backed by two structures kept in sync on every write:

- A **skip list**, which keeps members ordered by score. This is what gives `ZRANGE`/`ZRANGEBYSCORE`/`ZRANK` their `O(log n)` behavior — it's a probabilistic multi-level linked list, similar in spirit to a balanced tree.
- A **hash table**, mapping member → score directly. This is what gives `ZSCORE` its `O(1)` lookup — no traversal needed at all.

Every `ZADD` updates both structures, which is why writes are `O(log n)` rather than `O(1)`.
