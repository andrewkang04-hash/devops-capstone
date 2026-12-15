"""Database access. SQLite for tests and quick local runs, PostgreSQL everywhere else."""

import logging
import time

from sqlalchemy import Boolean, Column, Integer, MetaData, String, Table, create_engine, text
from sqlalchemy.engine import Engine

log = logging.getLogger("taskapi.db")

metadata = MetaData()
tasks = Table(
    "tasks",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("title", String(200), nullable=False),
    Column("done", Boolean, nullable=False, default=False),
)

_engine: Engine | None = None


def connect(url: str, attempts: int = 30, delay: float = 2.0) -> None:
    """Create the engine and the table. Retries because the database may start after the app."""
    global _engine
    _engine = create_engine(url, pool_pre_ping=True)
    for attempt in range(1, attempts + 1):
        try:
            with _engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            metadata.create_all(_engine)
            return
        except Exception as exc:
            if attempt == attempts:
                raise
            log.warning(
                "database not reachable, retrying",
                extra={"extra_fields": {"attempt": attempt, "error": str(exc)}},
            )
            time.sleep(delay)


def engine() -> Engine:
    if _engine is None:
        raise RuntimeError("database not initialised; call connect() first")
    return _engine


def disconnect() -> None:
    global _engine
    if _engine is not None:
        _engine.dispose()
        _engine = None
