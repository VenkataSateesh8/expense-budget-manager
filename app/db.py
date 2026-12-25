"""MySQL connectivity and small query helpers (all queries are parameterised)."""
import re
from contextlib import contextmanager
from pathlib import Path

import mysql.connector
from flask import current_app, g

SQL_DIR = Path(__file__).resolve().parents[1] / "database"


def _connect(settings, with_database=True):
    params = {
        "host": settings["DB_HOST"],
        "port": settings["DB_PORT"],
        "user": settings["DB_USER"],
        "password": settings["DB_PASSWORD"],
        "charset": "utf8mb4",
        "autocommit": True,
        "connection_timeout": 10,
    }
    if with_database:
        params["database"] = settings["DB_NAME"]
    return mysql.connector.connect(**params)


def get_connection():
    """Return the connection for the current request, opening it if needed."""
    if "db" not in g:
        g.db = _connect(current_app.config)
    return g.db


def close_connection(_exception=None):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def query_all(sql, params=()):
    cursor = get_connection().cursor(dictionary=True)
    try:
        cursor.execute(sql, params)
        return cursor.fetchall()
    finally:
        cursor.close()


def query_one(sql, params=()):
    rows = query_all(sql, params)
    return rows[0] if rows else None


def execute(sql, params=()):
    """Run a write statement and return the last inserted id."""
    cursor = get_connection().cursor()
    try:
        cursor.execute(sql, params)
        return cursor.lastrowid
    finally:
        cursor.close()


@contextmanager
def transaction():
    """Commit on success, roll back on any error."""
    conn = get_connection()
    conn.start_transaction()
    try:
        yield conn
        conn.commit()
    except BaseException:
        conn.rollback()
        raise


def _statements(path):
    text = path.read_text(encoding="utf-8")
    text = re.sub(r"^\s*--.*$", "", text, flags=re.MULTILINE)
    return [s.strip() for s in text.split(";") if s.strip()]


def init_database(settings, reset=False):
    """Create the database if missing, then apply the schema and seed scripts."""
    name = settings["DB_NAME"]
    if not re.fullmatch(r"[A-Za-z0-9_]+", name):
        raise ValueError("DB_NAME may contain only letters, digits and underscores.")

    server = _connect(settings, with_database=False)
    try:
        cursor = server.cursor()
        # Skip CREATE when it exists, so a user without that privilege still works.
        cursor.execute("SELECT 1 FROM information_schema.schemata WHERE schema_name = %s", (name,))
        if not cursor.fetchall():
            cursor.execute(f"CREATE DATABASE `{name}` CHARACTER SET utf8mb4")
        cursor.execute(f"USE `{name}`")
        if reset:
            for table in ("budgets", "transactions", "categories"):
                cursor.execute(f"DROP TABLE IF EXISTS {table}")
        for script in ("schema.sql", "seed.sql"):
            for statement in _statements(SQL_DIR / script):
                cursor.execute(statement)
        cursor.close()
    finally:
        server.close()
