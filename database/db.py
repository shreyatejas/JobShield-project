"""
Tiny database layer. SQLite is the default (zero setup); set DB_BACKEND=mysql to use MySQL instead.
Queries are written once with '?' placeholders and converted for MySQL automatically.
"""
import sqlite3
from contextlib import contextmanager
from pathlib import Path

import pandas as pd

from config import Config

SCHEMA_DIR = Path(__file__).resolve().parent
IS_MYSQL = Config.DB_BACKEND == "mysql"


def _connect():
    if IS_MYSQL:
        import mysql.connector  # pip install mysql-connector-python

        return mysql.connector.connect(
            host=Config.MYSQL_HOST, port=Config.MYSQL_PORT, user=Config.MYSQL_USER,
            password=Config.MYSQL_PASSWORD, database=Config.MYSQL_DATABASE,
        )
    Path(Config.SQLITE_PATH).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(Config.SQLITE_PATH)
    conn.row_factory = sqlite3.Row
    return conn


@contextmanager
def connection():
    conn = _connect()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _sql(sql: str) -> str:
    return sql.replace("?", "%s") if IS_MYSQL else sql


def query(sql: str, params=()):
    """Return a list of dict rows."""
    with connection() as conn:
        if IS_MYSQL:
            cur = conn.cursor(dictionary=True)
            cur.execute(_sql(sql), params)
            return cur.fetchall()
        return [dict(r) for r in conn.execute(sql, params).fetchall()]


def execute(sql: str, params=()):
    """Run a write statement; returns the new row id."""
    with connection() as conn:
        cur = conn.cursor()
        cur.execute(_sql(sql), params)
        return cur.lastrowid


def init_db():
    """Create tables and seed demo cases from data/scam_cases.csv when the table is empty."""
    schema = SCHEMA_DIR / ("schema_mysql.sql" if IS_MYSQL else "schema_sqlite.sql")
    statements = [s.strip() for s in schema.read_text(encoding="utf-8").split(";") if s.strip()]
    with connection() as conn:
        cur = conn.cursor()
        for stmt in statements:
            # skip comment-only chunks
            if all(line.strip().startswith("--") or not line.strip() for line in stmt.splitlines()):
                continue
            cur.execute(stmt)

    count = query("SELECT COUNT(*) AS n FROM scam_cases")[0]["n"]
    if count == 0 and Path(Config.SEED_CASES_CSV).exists():
        df = pd.read_csv(Config.SEED_CASES_CSV).fillna("")
        cols = ["report_date", "city", "company", "scam_type", "platform", "victim_type", "amount_lost", "risk_score", "reason"]
        with connection() as conn:
            cur = conn.cursor()
            sql = _sql(f"INSERT INTO scam_cases ({', '.join(cols)}, source) VALUES ({', '.join(['?'] * len(cols))}, 'seed')")
            for row in df[cols].itertuples(index=False):
                cur.execute(sql, tuple(row[:6]) + (int(row[6]), int(row[7]), row[8]))
        print(f"[db] seeded {len(df)} demo cases")
