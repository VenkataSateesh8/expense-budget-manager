"""Create the database, tables and default categories.

Usage:
    python scripts/init_db.py           # safe to run repeatedly
    python scripts/init_db.py --reset   # DROPS all app tables first
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import mysql.connector  # noqa: E402

from app.db import init_database  # noqa: E402
from config import Config  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description="Initialise the database.")
    parser.add_argument("--reset", action="store_true", help="drop all tables first (deletes data)")
    args = parser.parse_args()

    if args.reset:
        answer = input(f"Delete ALL data in '{Config.DB_NAME}'? Type 'yes' to continue: ")
        if answer.strip().lower() != "yes":
            print("Aborted.")
            return

    settings = {k: getattr(Config, k) for k in ("DB_HOST", "DB_PORT", "DB_USER", "DB_PASSWORD", "DB_NAME")}
    try:
        init_database(settings, reset=args.reset)
    except mysql.connector.Error as exc:
        sys.exit(f"Database setup failed: {exc}")
    print(f"Database '{Config.DB_NAME}' is ready.")


if __name__ == "__main__":
    main()
