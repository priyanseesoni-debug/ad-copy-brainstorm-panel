"""SQLAlchemy database setup optimized for hosted Neon PostgreSQL."""

import logging
from typing import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings

logger = logging.getLogger(__name__)


class Base(DeclarativeBase):
    """Base declarative class for SQLAlchemy ORM models."""


def create_db_engine(database_url: str | None = None) -> Engine:
    """Create a configured SQLAlchemy engine for PostgreSQL (or test DB URL)."""
    settings = get_settings()
    url = (database_url or settings.get_normalized_database_url()).strip()

    if not url:
        raise RuntimeError(
            "DATABASE_URL is not configured. Set DATABASE_URL to your Neon PostgreSQL "
            "connection string (including ?sslmode=require) in your environment or .env file."
        )

    kwargs: dict = {
        "pool_pre_ping": True,
        "future": True,
    }

    if url.startswith("postgresql"):
        # Connection pool tuning for hosted serverless PostgreSQL (Neon)
        kwargs.update(
            {
                "pool_size": 5,
                "max_overflow": 10,
                "pool_recycle": 300,
                "pool_timeout": 30,
                "connect_args": {
                    "connect_timeout": 15,
                },
            }
        )
    elif url.startswith("sqlite"):
        kwargs["connect_args"] = {"check_same_thread": False}

    return create_engine(url, **kwargs)


_engine: Engine | None = None
_SessionLocal: sessionmaker[Session] | None = None


def get_engine() -> Engine:
    """Lazily create and return the singleton SQLAlchemy engine."""
    global _engine
    if _engine is None:
        _engine = create_db_engine()
    return _engine


def get_session_factory() -> sessionmaker[Session]:
    """Lazily create and return the SQLAlchemy session factory."""
    global _SessionLocal
    if _SessionLocal is None:
        _SessionLocal = sessionmaker(
            bind=get_engine(),
            autocommit=False,
            autoflush=False,
            expire_on_commit=False,
        )
    return _SessionLocal


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a database session per request."""
    session_factory = get_session_factory()
    db = session_factory()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Initialize all database tables in PostgreSQL."""
    # Import models so metadata is populated before create_all
    from app import models  # noqa: F401

    engine = get_engine()
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        Base.metadata.create_all(bind=engine)
        logger.info("Database connection verified and tables initialized.")
    except SQLAlchemyError as exc:
        logger.error("Failed to connect to PostgreSQL or initialize tables: %s", exc)
        raise RuntimeError(
            "Unable to connect to Neon PostgreSQL database. Verify DATABASE_URL, "
            "sslmode=require, network access, and credentials."
        ) from exc
