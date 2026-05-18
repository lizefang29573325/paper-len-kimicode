"""Chat history persistence service."""
from __future__ import annotations

from sqlalchemy.orm import Session

from models.db_models import ChatHistory


class ChatService:
    """Store and retrieve chat messages for paper conversations."""

    @staticmethod
    def save_message(
        db: Session,
        session_id: str,
        paper_id: str,
        role: str,
        content: str,
    ) -> dict:
        msg = ChatHistory(
            session_id=session_id,
            paper_id=paper_id,
            role=role,
            content=content,
        )
        db.add(msg)
        db.commit()
        db.refresh(msg)
        return msg.to_dict()

    @staticmethod
    def get_history(
        db: Session,
        paper_id: str | None = None,
        session_id: str | None = None,
        limit: int = 200,
    ) -> list[dict]:
        query = db.query(ChatHistory)
        if paper_id:
            query = query.filter(ChatHistory.paper_id == paper_id)
        if session_id:
            query = query.filter(ChatHistory.session_id == session_id)
        msgs = query.order_by(ChatHistory.created_at.asc()).limit(limit).all()
        return [m.to_dict() for m in msgs]

    @staticmethod
    def clear_history(db: Session, paper_id: str | None = None) -> int:
        query = db.query(ChatHistory)
        if paper_id:
            query = query.filter(ChatHistory.paper_id == paper_id)
        count = query.count()
        query.delete(synchronize_session=False)
        db.commit()
        return count
