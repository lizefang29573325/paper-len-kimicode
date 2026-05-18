"""User preference management (single-user personal tool)."""
from __future__ import annotations

import json
from sqlalchemy.orm import Session

from models.db_models import UserPreference


class UserService:
    """Manage user preferences and interests."""

    @staticmethod
    def get_or_create_preferences(db: Session) -> dict:
        pref = db.query(UserPreference).first()
        if not pref:
            pref = UserPreference()
            db.add(pref)
            db.commit()
            db.refresh(pref)
        return pref.to_dict()

    @staticmethod
    def update_preferences(
        db: Session,
        interests: list[str] | None = None,
        categories: list[str] | None = None,
    ) -> dict:
        pref = db.query(UserPreference).first()
        if not pref:
            pref = UserPreference()
            db.add(pref)

        if interests is not None:
            pref.interests = json.dumps(interests, ensure_ascii=False)
        if categories is not None:
            pref.categories = json.dumps(categories, ensure_ascii=False)

        db.commit()
        db.refresh(pref)
        return pref.to_dict()
