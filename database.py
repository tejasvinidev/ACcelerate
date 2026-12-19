import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DB_PATH = ROOT / "accelerate.db"


def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def database():
    conn = get_db_connection()
    try:
        with conn:
            yield conn
    finally:
        conn.close()


def init_db():
    with database() as conn:
        conn.executescript((ROOT / "schema.sql").read_text(encoding="utf-8"))


def save_user(info):
    values = (
        info["handle"],
        None if info["rating"] == "Unrated" else info["rating"],
        None if info["rank"] == "Unranked" else info["rank"],
        None if info["max_rating"] == "Unrated" else info["max_rating"],
        None if info["max_rank"] == "Unranked" else info["max_rank"],
    )
    with database() as conn:
        conn.execute("""
            INSERT INTO users (handle, rating, rank, max_rating, max_rank)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(handle) DO UPDATE SET
                handle = excluded.handle, rating = excluded.rating,
                rank = excluded.rank, max_rating = excluded.max_rating,
                max_rank = excluded.max_rank, last_updated = CURRENT_TIMESTAMP
        """, values)


def get_user(handle):
    with database() as conn:
        return conn.execute("SELECT * FROM users WHERE handle = ?", (handle,)).fetchone()


def cache_problems(problems):
    rows = []
    for p in problems:
        if p.get("contestId") is None or not p.get("index"):
            continue
        rows.append((p["contestId"], p["index"], p["name"],
                     p.get("rating"), json.dumps(p.get("tags", []))))
    if not rows:
        raise ValueError("No usable problems. Existing cache left intact.")
    with database() as conn:
        conn.executemany("""
            INSERT INTO problems (contest_id, problem_index, name, rating, tags)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(contest_id, problem_index) DO UPDATE SET
                name = excluded.name, rating = excluded.rating,
                tags = excluded.tags, last_updated = CURRENT_TIMESTAMP
        """, rows)
    return len(rows)


def search_problems(query):
    with database() as conn:
        return conn.execute("""
            SELECT * FROM problems
            WHERE instr(lower(name), lower(?)) > 0
               OR lower(contest_id || problem_index) = lower(?)
            ORDER BY contest_id DESC, problem_index LIMIT 30
        """, (query, query)).fetchall()


def get_practice_list(user_id):
    with database() as conn:
        return conn.execute("""
            SELECT p.*, l.status FROM practice_list AS l
            JOIN problems AS p ON p.id = l.problem_id
            WHERE l.user_id = ? ORDER BY l.created_at DESC, l.id DESC
        """, (user_id,)).fetchall()


def change_practice(user_id, problem_id, action):
    with database() as conn:
        if action == "save":
            conn.execute("""
                INSERT INTO practice_list (user_id, problem_id) VALUES (?, ?)
                ON CONFLICT(user_id, problem_id) DO NOTHING
            """, (user_id, problem_id))
        elif action == "remove":
            conn.execute("DELETE FROM practice_list WHERE user_id=? AND problem_id=?",
                         (user_id, problem_id))
        elif action in ("Solved", "Todo"):
            conn.execute("""
                UPDATE practice_list SET status=? WHERE user_id=? AND problem_id=?
            """, (action, user_id, problem_id))
        else:
            raise ValueError("Unknown practice action")


def get_cached_problems(min_rating, max_rating):
    with database() as conn:
        rows = conn.execute("""
            SELECT id, contest_id, problem_index,
                   name, rating, tags
            FROM problems
            WHERE rating BETWEEN ? AND ?
        """, (min_rating, max_rating)).fetchall()

    problems = []

    for row in rows:
        problem = {
            "id": row["id"],
            "contest_id": row["contest_id"],
            "index": row["problem_index"],
            "name": row["name"],
            "rating": row["rating"],
            "tags": json.loads(row["tags"] or "[]")
        }

        problems.append(problem)

    return problems


if __name__ == "__main__":
    init_db()
    print(f"Database ready at {DB_PATH}")
