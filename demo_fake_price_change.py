"""Create a one-run fake price change for portfolio screenshots.

This only changes the stored previous price in SQLite. It does not change the
live website. Run the normal monitor immediately after this script.
"""

import sqlite3
from pathlib import Path
import sys

DB_PATH = Path(__file__).resolve().parent / "data" / "products.db"


def main() -> int:
    if not DB_PATH.exists():
        print("Database not found. Run the monitor once first.")
        return 1

    amount = float(sys.argv[1]) if len(sys.argv) > 1 else 5.00

    with sqlite3.connect(DB_PATH) as db:
        row = db.execute(
            "SELECT url, name, price FROM products ORDER BY name LIMIT 1"
        ).fetchone()
        if not row:
            print("No products found. Run the monitor once first.")
            return 1

        url, name, current_price = row
        fake_previous_price = max(0.01, float(current_price) + amount)
        db.execute(
            "UPDATE products SET price = ? WHERE url = ?",
            (fake_previous_price, url),
        )

    print("Fake price change prepared for portfolio testing.")
    print(f"Product: {name}")
    print(f"Stored previous price: £{fake_previous_price:.2f}")
    print(f"Live price on next run: £{float(current_price):.2f}")
    print("Now run: python -m src.main")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
