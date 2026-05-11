from functools import lru_cache
from pathlib import Path

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from .config import get_config


class Base(DeclarativeBase):
    pass


@lru_cache(maxsize=1)
def get_engine():
    cfg = get_config()
    url = cfg.database_url
    is_sqlite = url.startswith("sqlite")
    connect_args = {"check_same_thread": False} if is_sqlite else {}
    if is_sqlite:
        # Ensure parent dir exists for file-backed SQLite (sqlite:///./data/app.db).
        # The path is everything after the third slash.
        path_part = url.split("///", 1)[1] if "///" in url else ""
        if path_part and path_part != ":memory:":
            Path(path_part).parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(url, connect_args=connect_args, future=True)
    if is_sqlite:
        @event.listens_for(engine, "connect")
        def _fk_on(dbapi_conn, _):
            cur = dbapi_conn.cursor()
            cur.execute("PRAGMA foreign_keys=ON")
            cur.close()
    return engine


@lru_cache(maxsize=1)
def _session_factory():
    return sessionmaker(bind=get_engine(), autoflush=False, autocommit=False, future=True)


def get_db():
    """FastAPI dependency yielding a Session and closing it after the request."""
    SessionLocal = _session_factory()
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def open_session():
    """Plain context manager-friendly session for CLI scripts."""
    return _session_factory()()
