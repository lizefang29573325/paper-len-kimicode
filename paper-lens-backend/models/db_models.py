"""SQLite database models for Paper-Lens v2.0 (lightweight edition)."""
from __future__ import annotations

import json
from datetime import datetime, date
from typing import Optional

from sqlalchemy import (
    create_engine,
    Column,
    Integer,
    String,
    Text,
    Date,
    DateTime,
    Boolean,
    func,
)
from sqlalchemy.orm import declarative_base, sessionmaker, Session

Base = declarative_base()


class Paper(Base):
    """Paper metadata stored in SQLite."""
    __tablename__ = "papers"

    id = Column(String(50), primary_key=True)  # arXiv ID or UUID
    title = Column(Text, nullable=False)
    abstract = Column(Text, default="")
    authors = Column(Text, default="[]")  # JSON list
    categories = Column(Text, default="[]")  # JSON list
    source_url = Column(String(500), default="")
    pdf_path = Column(String(500), nullable=True)
    published_at = Column(Date, nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    liked = Column(Boolean, default=False)
    bookmarked = Column(Boolean, default=False)
    view_count = Column(Integer, default=0)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "abstract": self.abstract,
            "authors": json.loads(self.authors) if self.authors else [],
            "categories": json.loads(self.categories) if self.categories else [],
            "source_url": self.source_url,
            "pdf_path": self.pdf_path,
            "published_at": self.published_at.isoformat() if self.published_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "liked": self.liked,
            "bookmarked": self.bookmarked,
            "view_count": self.view_count,
        }


class UserPreference(Base):
    """Single-row user preference store (personal tool, no auth)."""
    __tablename__ = "user_preferences"

    id = Column(Integer, primary_key=True)
    interests = Column(Text, default="[]")  # JSON list of interest strings
    categories = Column(Text, default="[]")  # JSON list of arXiv categories
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "interests": json.loads(self.interests) if self.interests else [],
            "categories": json.loads(self.categories) if self.categories else [],
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class ChatHistory(Base):
    """Persistent chat history for paper conversations."""
    __tablename__ = "chat_history"

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(String(100), nullable=False, index=True)
    paper_id = Column(String(50), nullable=False, index=True)
    role = Column(String(20), nullable=False)  # "user" | "assistant"
    content = Column(Text, default="")
    created_at = Column(DateTime, server_default=func.now())

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "session_id": self.session_id,
            "paper_id": self.paper_id,
            "role": self.role,
            "content": self.content,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class UserInteraction(Base):
    """Track user interactions for lightweight recommendation."""
    __tablename__ = "user_interactions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    paper_id = Column(String(50), nullable=False, index=True)
    interaction_type = Column(String(20), nullable=False)  # like / bookmark / view / dismiss
    created_at = Column(DateTime, server_default=func.now())

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "paper_id": self.paper_id,
            "interaction_type": self.interaction_type,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
