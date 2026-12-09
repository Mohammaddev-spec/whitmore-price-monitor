import sqlite3
from pathlib import Path
from typing import Any


DB_PATH = Path(__file__).resolve().parents[1] / "data" / "products.db"


def connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def initialize() -> None:
    with connect() as db:
        db.executescript(
            '''
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                url TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                price REAL NOT NULL,
                image_url TEXT,
                description TEXT,
                options TEXT,
                first_seen TEXT NOT NULL,
                last_seen TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS price_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_url TEXT NOT NULL,
                price REAL NOT NULL,
                checked_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                started_at TEXT NOT NULL,
                finished_at TEXT NOT NULL,
                products_found INTEGER NOT NULL,
                price_changes INTEGER NOT NULL,
                errors INTEGER NOT NULL DEFAULT 0
            );
            '''
        )


def get_current_prices() -> dict[str, float]:
    with connect() as db:
        rows = db.execute("SELECT url, price FROM products").fetchall()
    return {row["url"]: row["price"] for row in rows}


def save_products(
    products: list[dict[str, Any]],
    checked_at: str,
) -> list[dict[str, Any]]:
    initialize()
    previous = get_current_prices()
    changes: list[dict[str, Any]] = []

    with connect() as db:
        for product in products:
            url = product["url"]
            old_price = previous.get(url)

            db.execute(
                '''
                INSERT INTO products
                    (url, name, price, image_url, description, options,
                     first_seen, last_seen)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(url) DO UPDATE SET
                    name=excluded.name,
                    price=excluded.price,
                    image_url=excluded.image_url,
                    description=excluded.description,
                    options=excluded.options,
                    last_seen=excluded.last_seen
                ''',
                (
                    url,
                    product["name"],
                    product["price"],
                    product.get("image_url"),
                    product.get("description"),
                    product.get("options"),
                    checked_at,
                    checked_at,
                ),
            )

            db.execute(
                '''
                INSERT INTO price_history (product_url, price, checked_at)
                VALUES (?, ?, ?)
                ''',
                (url, product["price"], checked_at),
            )

            if old_price is not None and old_price != product["price"]:
                changes.append(
                    {
                        "url": url,
                        "name": product["name"],
                        "old_price": old_price,
                        "new_price": product["price"],
                        "change": product["price"] - old_price,
                        "change_percent": (
                            (product["price"] - old_price) / old_price * 100
                            if old_price
                            else 0.0
                        ),
                    }
                )

        return changes


def record_run(
    started_at: str,
    finished_at: str,
    products_found: int,
    price_changes: int,
    errors: int = 0,
) -> None:
    with connect() as db:
        db.execute(
            '''
            INSERT INTO runs
                (started_at, finished_at, products_found, price_changes, errors)
            VALUES (?, ?, ?, ?, ?)
            ''',
            (started_at, finished_at, products_found, price_changes, errors),
        )


def load_products() -> list[dict[str, Any]]:
    initialize()
    with connect() as db:
        rows = db.execute(
            '''
            SELECT url, name, price, image_url, description, options,
                   first_seen, last_seen
            FROM products
            ORDER BY name
            '''
        ).fetchall()
    return [dict(row) for row in rows]
