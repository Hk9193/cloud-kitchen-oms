"""
SQLAlchemy engine + session factory.

WHY SQLAlchemy over raw psycopg or an ORM like Tortoise:
- SQLAlchemy is the most mature Python ORM, has first-class Alembic migration
  support, and works with FastAPI's dependency-injection pattern cleanly via
  a `get_db` generator (yields a session, always closes it after the request).
- Alternative considered: Tortoise ORM (async-native, Django-like) — lighter,
  but smaller ecosystem and weaker migration tooling than Alembic. We chose
  SQLAlchemy + Alembic because they're the de facto production standard.

We use the sync SQLAlchemy API (not asyncpg/async session) for Phase 1 to keep
things simple and easy to debug. Endpoints that need real concurrency (e.g. the
websocket order broadcast) don't depend on this session directly.
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.core.config import settings

# pool_pre_ping=True: WHY -> VPS/cloud Postgres connections can be silently
# dropped after idle periods (firewalls, managed DB restarts). pre_ping issues
# a lightweight "SELECT 1" before handing a connection out of the pool, so a
# stale connection is replaced instead of causing a mysterious 500 error.
engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True, future=True)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)


class Base(DeclarativeBase):
    """Base class every ORM model inherits from, so Alembic can autodiscover metadata."""
    pass


def get_db():
    """
    FastAPI dependency. WHY a generator instead of returning a session directly:
    FastAPI's `Depends()` treats generator functions specially — it runs code
    after the `yield` as teardown (finally-block equivalent), guaranteeing the
    DB connection is returned to the pool even if the endpoint raises an error.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
