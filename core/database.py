import sqlite3
import time
from config import DB_PATH

_conn = None


def _get():
    global _conn
    if _conn is None:
        _conn = sqlite3.connect(DB_PATH, check_same_thread=False)
        _conn.execute("PRAGMA journal_mode=WAL")
        _init()
    return _conn


def _init():
    c = _conn
    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            first_name TEXT,
            joined_at INTEGER,
            banned INTEGER DEFAULT 0,
            encode_count INTEGER DEFAULT 0
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS encodes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            tool TEXT,
            filename TEXT,
            lines INTEGER,
            bytes INTEGER,
            ts INTEGER
        )
    """)
    c.commit()


def _now():
    return int(time.time())


def add_user(user_id, username, first_name):
    c = _get()
    c.execute(
        "INSERT OR IGNORE INTO users (user_id, username, first_name, joined_at) VALUES (?, ?, ?, ?)",
        (user_id, username, first_name, _now()),
    )
    c.execute(
        "UPDATE users SET username=?, first_name=? WHERE user_id=?",
        (username, first_name, user_id),
    )
    c.commit()


def is_banned(user_id):
    c = _get()
    row = c.execute("SELECT banned FROM users WHERE user_id=?", (user_id,)).fetchone()
    return bool(row and row[0])


def ban_user(user_id):
    c = _get()
    c.execute("UPDATE users SET banned=1 WHERE user_id=?", (user_id,))
    c.commit()


def unban_user(user_id):
    c = _get()
    c.execute("UPDATE users SET banned=0 WHERE user_id=?", (user_id,))
    c.commit()


def log_encode(user_id, tool, filename, lines, bytes_):
    c = _get()
    c.execute(
        "INSERT INTO encodes (user_id, tool, filename, lines, bytes, ts) VALUES (?, ?, ?, ?, ?, ?)",
        (user_id, tool, filename, lines, bytes_, _now()),
    )
    c.execute("UPDATE users SET encode_count = encode_count + 1 WHERE user_id=?", (user_id,))
    c.commit()


def total_users():
    c = _get()
    return c.execute("SELECT COUNT(*) FROM users").fetchone()[0]


def total_encodes():
    c = _get()
    return c.execute("SELECT COUNT(*) FROM encodes").fetchone()[0]


def all_users():
    c = _get()
    return c.execute(
        "SELECT user_id, username, first_name, encode_count FROM users ORDER BY user_id"
    ).fetchall()


def leaderboard(limit=10, since_ts=None):
    c = _get()
    if since_ts is None:
        rows = c.execute("""
            SELECT u.user_id, u.username, u.first_name, COUNT(e.id) AS cnt
            FROM encodes e JOIN users u ON e.user_id = u.user_id
            GROUP BY e.user_id
            ORDER BY cnt DESC
            LIMIT ?
        """, (limit,)).fetchall()
    else:
        rows = c.execute("""
            SELECT u.user_id, u.username, u.first_name, COUNT(e.id) AS cnt
            FROM encodes e JOIN users u ON e.user_id = u.user_id
            WHERE e.ts >= ?
            GROUP BY e.user_id
            ORDER BY cnt DESC
            LIMIT ?
        """, (since_ts, limit)).fetchall()
    return rows


def tool_stats():
    c = _get()
    return c.execute(
        "SELECT tool, COUNT(*) FROM encodes GROUP BY tool ORDER BY COUNT(*) DESC"
    ).fetchall()


def user_encodes_since(user_id, since_ts):
    c = _get()
    return c.execute(
        "SELECT COUNT(*) FROM encodes WHERE user_id=? AND ts>=?",
        (user_id, since_ts),
    ).fetchone()[0]


def encodes_since(since_ts):
    c = _get()
    return c.execute(
        "SELECT COUNT(*) FROM encodes WHERE ts>=?",
        (since_ts,),
    ).fetchone()[0]