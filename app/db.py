"""Database engine, session factory, and FastAPI dependency.

SQLite via SQLAlchemy 2.0. `init_db()` creates tables on startup; `get_db()` is the
per-request session dependency injected into routes.
"""
from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import DATABASE_URL

# check_same_thread=False is required because FastAPI may use the connection
# across threads; SQLite is otherwise single-threaded by default.
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    """Declarative base for all ORM models."""


def init_db() -> None:
    """Create all tables if they do not yet exist."""
    # Import models so they register with Base.metadata before create_all.
    from app import models  # noqa: F401

    Base.metadata.create_all(bind=engine)


def get_db() -> Iterator[Session]:
    """Yield a request-scoped session, always closed afterward."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
