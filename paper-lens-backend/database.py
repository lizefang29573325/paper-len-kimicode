"""SQLite database setup for Paper-Lens."""
from __future__ import annotations

from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session

from models.db_models import Base

DB_PATH = Path(__file__).parent / "paper_lens.db"
ENGINE = create_engine(f"sqlite:///{DB_PATH}", connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=ENGINE, autocommit=False, autoflush=False)


def init_db() -> None:
    """Create all tables if they don't exist."""
    Base.metadata.create_all(bind=ENGINE)


def get_db() -> Session:
    """Get a new DB session. Caller should close it."""
    return SessionLocal()
