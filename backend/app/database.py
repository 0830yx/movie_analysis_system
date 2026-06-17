import json
import sqlite3
from contextlib import contextmanager

import bcrypt

from .config import DB_PATH, SCHEMA_PATH, DEFAULT_ADMIN


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(plain: str, hashed: str) -> bool:
    return bcrypt.checkpw(plain.encode(), hashed.encode())


def get_connection() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    conn = get_connection()
    conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
    _migrate_browse_history(conn)
    _migrate_chat(conn)
    _migrate_social(conn)
    conn.commit()
    _seed_admin(conn)
    conn.close()


def _migrate_browse_history(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        DELETE FROM browse_history
        WHERE id NOT IN (
            SELECT MAX(id) FROM browse_history GROUP BY user_id, movie_id
        )
        """
    )
    conn.execute(
        """
        CREATE UNIQUE INDEX IF NOT EXISTS idx_browse_history_user_movie
        ON browse_history(user_id, movie_id)
        """
    )


def _migrate_chat(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS chat_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('user', 'assistant')),
            content TEXT NOT NULL,
            source TEXT,
            model TEXT,
            tools_used TEXT DEFAULT '[]',
            movies TEXT DEFAULT '[]',
            suggestions TEXT DEFAULT '[]',
            created_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (user_id) REFERENCES users(id)
        );
        CREATE INDEX IF NOT EXISTS idx_chat_messages_user ON chat_messages(user_id, id);
        CREATE TABLE IF NOT EXISTS chat_context (
            user_id INTEGER PRIMARY KEY,
            last_movie_id INTEGER,
            last_movie_title TEXT,
            updated_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (last_movie_id) REFERENCES movies(id)
        );
        """
    )


def _migrate_social(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS reviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            movie_id INTEGER NOT NULL,
            content TEXT NOT NULL,
            has_spoiler INTEGER DEFAULT 0,
            like_count INTEGER DEFAULT 0,
            created_at TEXT DEFAULT (datetime('now')),
            updated_at TEXT DEFAULT (datetime('now')),
            UNIQUE(user_id, movie_id),
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (movie_id) REFERENCES movies(id)
        );
        CREATE INDEX IF NOT EXISTS idx_reviews_movie ON reviews(movie_id, created_at DESC);
        CREATE INDEX IF NOT EXISTS idx_reviews_user ON reviews(user_id, created_at DESC);
        CREATE TABLE IF NOT EXISTS review_likes (
            user_id INTEGER NOT NULL,
            review_id INTEGER NOT NULL,
            created_at TEXT DEFAULT (datetime('now')),
            PRIMARY KEY (user_id, review_id),
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (review_id) REFERENCES reviews(id)
        );
        CREATE TABLE IF NOT EXISTS follows (
            follower_id INTEGER NOT NULL,
            following_id INTEGER NOT NULL,
            created_at TEXT DEFAULT (datetime('now')),
            PRIMARY KEY (follower_id, following_id),
            CHECK (follower_id != following_id),
            FOREIGN KEY (follower_id) REFERENCES users(id),
            FOREIGN KEY (following_id) REFERENCES users(id)
        );
        CREATE INDEX IF NOT EXISTS idx_follows_following ON follows(following_id);
        CREATE TABLE IF NOT EXISTS review_replies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            review_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            content TEXT NOT NULL,
            created_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (review_id) REFERENCES reviews(id),
            FOREIGN KEY (user_id) REFERENCES users(id)
        );
        CREATE INDEX IF NOT EXISTS idx_review_replies ON review_replies(review_id, created_at);
        CREATE TABLE IF NOT EXISTS watchlists (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            description TEXT DEFAULT '',
            is_public INTEGER DEFAULT 1,
            created_at TEXT DEFAULT (datetime('now')),
            updated_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (user_id) REFERENCES users(id)
        );
        CREATE INDEX IF NOT EXISTS idx_watchlists_user ON watchlists(user_id, updated_at DESC);
        CREATE TABLE IF NOT EXISTS watchlist_items (
            watchlist_id INTEGER NOT NULL,
            movie_id INTEGER NOT NULL,
            note TEXT DEFAULT '',
            added_at TEXT DEFAULT (datetime('now')),
            PRIMARY KEY (watchlist_id, movie_id),
            FOREIGN KEY (watchlist_id) REFERENCES watchlists(id),
            FOREIGN KEY (movie_id) REFERENCES movies(id)
        );
        CREATE TABLE IF NOT EXISTS watchlist_saves (
            user_id INTEGER NOT NULL,
            watchlist_id INTEGER NOT NULL,
            created_at TEXT DEFAULT (datetime('now')),
            PRIMARY KEY (user_id, watchlist_id),
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (watchlist_id) REFERENCES watchlists(id)
        );
        """
    )


def _seed_admin(conn: sqlite3.Connection) -> None:
    row = conn.execute("SELECT id FROM users WHERE username = ?", (DEFAULT_ADMIN["username"],)).fetchone()
    if row:
        return
    conn.execute(
        "INSERT INTO users (username, email, password_hash, nickname, is_admin) VALUES (?, ?, ?, ?, 1)",
        (
            DEFAULT_ADMIN["username"],
            DEFAULT_ADMIN["email"],
            hash_password(DEFAULT_ADMIN["password"]),
            "管理员",
        ),
    )
    conn.commit()


@contextmanager
def db_session():
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def row_to_movie(row: sqlite3.Row) -> dict:
    movie = dict(row)
    for field in ("genres", "keywords", "production_companies", "production_countries", "spoken_languages", "cast"):
        if movie.get(field):
            try:
                movie[field] = json.loads(movie[field])
            except json.JSONDecodeError:
                movie[field] = []
        else:
            movie[field] = []
    return movie
