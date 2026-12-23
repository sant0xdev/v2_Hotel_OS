from collections.abc import Iterator
from contextlib import contextmanager
import sqlite3
from pathlib import Path


@contextmanager
def connect(
    database: str | Path,
) -> Iterator[tuple[sqlite3.Connection, sqlite3.Cursor]]:
    conn = sqlite3.connect(database)
    try:
        conn.execute("PRAGMA foreign_keys = ON;")
        yield conn, conn.cursor()
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
