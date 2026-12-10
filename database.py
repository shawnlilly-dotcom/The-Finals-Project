import sqlite3
import hashlib
import hmac
import secrets
import sys
import os
from pathlib import Path
from contextlib import contextmanager

if getattr(sys, 'frozen', False):
    DATA_DIR = Path(os.environ.get('LOCALAPPDATA', Path.home())) / 'GameVault'
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    DATABASE = DATA_DIR / 'gamevault.db'
else:
    DATABASE = Path(__file__).resolve().parent / 'gamevault.db'

@contextmanager
def connect():
    connection = sqlite3.connect(DATABASE)
    try:
        connection.execute('PRAGMA foreign_keys = ON')
        with connection:
            yield connection
    finally:
        connection.close()


def create_database():
    with connect() as c:
        c.execute('BEGIN IMMEDIATE')
        c.execute('''CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL COLLATE NOCASE UNIQUE,
            password_hash TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP)''')
        c.execute('''CREATE TABLE IF NOT EXISTS games (
            id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL,
            genre TEXT, platform TEXT, status TEXT DEFAULT 'Not Started',
            rating INTEGER, user_id INTEGER REFERENCES users(id))''')
        if 'user_id' not in [row[1] for row in c.execute('PRAGMA table_info(games)')]:
            c.execute('ALTER TABLE games ADD COLUMN user_id INTEGER REFERENCES users(id)')
        c.execute('CREATE INDEX IF NOT EXISTS games_user_idx ON games(user_id)')


def hash_password(password):
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac('sha256', password.encode(), salt, 600000)
    return salt.hex() + ':' + digest.hex()


def register_user(username, password):
    username = username.strip()
    if not username or len(username) > 64:
        raise ValueError('Enter a username of 1 to 64 characters.')
    if not 8 <= len(password) <= 256:
        raise ValueError('Password must contain 8 to 256 characters.')
    password_hash = hash_password(password)
    with connect() as c:
        c.execute('BEGIN IMMEDIATE')
        first = c.execute('SELECT COUNT(*) FROM users').fetchone()[0] == 0
        try:
            cursor = c.execute('INSERT INTO users(username, password_hash) VALUES (?, ?)', (username, password_hash))
        except sqlite3.IntegrityError as error:
            raise ValueError('That username is already taken.') from error
        if first:
            c.execute('UPDATE games SET user_id = ? WHERE user_id IS NULL', (cursor.lastrowid,))


def authenticate_user(username, password):
    with connect() as c:
        row = c.execute('SELECT id, username, password_hash FROM users WHERE username = ?', (username.strip(),)).fetchone()
    if not row or len(password) > 256:
        return None
    salt, expected = row[2].split(':')
    actual = hashlib.pbkdf2_hmac('sha256', password.encode(), bytes.fromhex(salt), 600000)
    return (row[0], row[1]) if hmac.compare_digest(actual.hex(), expected) else None


def require_user(user_id):
    if not isinstance(user_id, int) or user_id <= 0:
        raise ValueError('Sign in first.')

def validate_rating(rating):
    if rating is None or str(rating).strip() == "":
        return None

    try:
        rating = int(str(rating).strip())
    except ValueError:
        raise ValueError(
            "Rating must be a whole number between 1 and 10."
        )

    if not 1 <= rating <= 10:
        raise ValueError(
            "Rating must be between 1 and 10."
        )

    return rating

def add_game(user_id, title, genre, platform, status, rating=None):
    require_user(user_id)
    rating = validate_rating(rating)

    with connect() as c:
        c.execute("""
            INSERT INTO games
            (user_id, title, genre, platform, status, rating)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (user_id, title, genre, platform, status, rating))


def get_games(user_id):
    require_user(user_id)
    with connect() as c:
        return c.execute('SELECT id, title, genre, platform, status, rating FROM games WHERE user_id = ? ORDER BY id DESC', (user_id,)).fetchall()


def search_games(user_id, title):
    require_user(user_id)
    with connect() as c:
        return c.execute('SELECT id, title, genre, platform, status, rating FROM games WHERE user_id = ? AND title LIKE ? COLLATE NOCASE ORDER BY id DESC', (user_id, f'%{title}%')).fetchall()


def update_game(user_id, game_id, title, genre, platform, status, rating=None):
    require_user(user_id)
    rating = validate_rating(rating)

    with connect() as c:
        return c.execute("""
            UPDATE games
            SET title = ?, genre = ?, platform = ?,
                status = ?, rating = ?
            WHERE id = ? AND user_id = ?
        """, (title, genre, platform, status, rating,
              game_id, user_id)).rowcount


def delete_game(user_id, game_id):
    require_user(user_id)
    with connect() as c:
        return c.execute('DELETE FROM games WHERE id = ? AND user_id = ?', (game_id, user_id)).rowcount


def get_dashboard_metrics(user_id):
    require_user(user_id)

    with connect() as c:
        row = c.execute("""
            SELECT
                COUNT(*),
                COUNT(CASE WHEN status = 'Not Started' THEN 1 END),
                COUNT(CASE WHEN status = 'In Progress' THEN 1 END),
                COUNT(CASE WHEN status = 'Completed' THEN 1 END),
                COUNT(DISTINCT NULLIF(TRIM(platform), ''))
            FROM games
            WHERE user_id = ?
        """, (user_id,)).fetchone()

    total, not_started, in_progress, completed, platforms = row

    completion_percentage = (
        round((completed / total) * 100, 1)
        if total > 0 else 0.0
    )

    return {
        'total': total,
        'not_started': not_started,
        'in_progress': in_progress,
        'completed': completed,
        'completion_percentage': completion_percentage,
        'platforms': platforms
    }

if __name__ == '__main__':
    create_database()
    print('GameVault database created successfully!')