"""Database engine and session factory."""

import sqlite3
from collections.abc import Iterator

from fastapi import Request
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from home_search_api.config import sqlite_file


class Base(DeclarativeBase):
    """Declarative base for all ORM models."""


def make_engine(database_url: str, *, read_only: bool = False) -> Engine:
    """Engine for ``database_url``.

    ``read_only`` opens a SQLite file with ``mode=ro&immutable=1``: no writes, no journal or
    lock files, so it works on a read-only filesystem (a database bundled with a deployment).
    """
    path = sqlite_file(database_url) if read_only else None
    if path is not None:
        uri = f"{path.resolve().as_uri()}?mode=ro&immutable=1"
        return create_engine(
            "sqlite://",
            creator=lambda: sqlite3.connect(uri, uri=True, check_same_thread=False),
        )
    connect_args = {"check_same_thread": False} if database_url.startswith("sqlite") else {}
    return create_engine(database_url, connect_args=connect_args)


def make_session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, expire_on_commit=False)


def get_session(request: Request) -> Iterator[Session]:
    """FastAPI dependency: one session per request, from the app's own session factory."""
    factory: sessionmaker[Session] = request.app.state.session_factory
    with factory() as session:
        yield session
