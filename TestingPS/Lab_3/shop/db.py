"""Работа с базой данных SQLite."""

import sqlite3

from flask import current_app, g

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    author TEXT NOT NULL,
    price INTEGER NOT NULL,
    description TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id),
    total INTEGER NOT NULL,
    promo_code TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS order_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    product_id INTEGER NOT NULL REFERENCES products(id),
    qty INTEGER NOT NULL,
    price INTEGER NOT NULL
);
"""

SEED_PRODUCTS = [
    ("1984", "Джордж Оруэлл", 59000, "Антиутопия о тотальном надзоре и цене свободы."),
    ("Мастер и Маргарита", "Михаил Булгаков", 74000, "Роман о добре, зле, любви и творчестве."),
    ("Пикник на обочине", "Аркадий и Борис Стругацкие", 62000, "Фантастика о Зоне и сталкерах."),
    ("Дюна", "Фрэнк Герберт", 89000, "Эпопея о пустынной планете Арракис."),
]


def get_db() -> sqlite3.Connection:
    """Возвращает соединение с БД для текущего запроса."""
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(_exception=None) -> None:
    """Закрывает соединение с БД в конце запроса."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db() -> None:
    """Создаёт таблицы и заполняет каталог начальными книгами."""
    db = get_db()
    db.executescript(SCHEMA)
    count = db.execute("SELECT COUNT(*) AS n FROM products").fetchone()["n"]
    if count == 0:
        db.executemany(
            "INSERT INTO products (title, author, price, description) VALUES (?, ?, ?, ?)",
            SEED_PRODUCTS,
        )
    db.commit()
