"""Lightweight recommendation engine based on tag matching."""
from __future__ import annotations

import json
from datetime import datetime, timedelta
from sqlalchemy.orm import Session

from models.db_models import Paper, UserPreference, UserInteraction


class RecommendationService:
    """Simple tag-based recommendation without heavy embeddings."""

    @staticmethod
    def get_recommendations(db: Session, limit: int = 20) -> list[dict]:
        """Score papers based on user interests + interaction signals."""
        pref = db.query(UserPreference).first()
        user_categories = set()
        if pref and pref.categories:
            user_categories = set(json.loads(pref.categories))
        if pref and pref.interests:
            user_categories.update(json.loads(pref.interests))

        # Gather interaction signals
        interactions = db.query(UserInteraction).all()
        liked_paper_ids = set()
        dismissed_paper_ids = set()
        for i in interactions:
            if i.interaction_type in ("like", "bookmark"):
                liked_paper_ids.add(i.paper_id)
            elif i.interaction_type == "dismiss":
                dismissed_paper_ids.add(i.paper_id)

        # Fetch recent papers (last 90 days)
        cutoff = datetime.now() - timedelta(days=90)
        papers = (
            db.query(Paper)
            .filter(Paper.created_at >= cutoff)
            .order_by(Paper.created_at.desc())
            .limit(200)
            .all()
        )

        scored = []
        for p in papers:
            if p.id in dismissed_paper_ids:
                continue

            score = 0.0
            paper_cats = set(json.loads(p.categories)) if p.categories else set()

            # Category overlap with user interests
            if user_categories:
                overlap = len(user_categories & paper_cats)
                score += overlap * 2.0

            # Boost liked papers slightly (already seen but positive)
            if p.id in liked_paper_ids:
                score += 1.0

            # Boost highly viewed papers
            score += (p.view_count or 0) * 0.05

            # Recency boost (newer = higher)
            age_days = (datetime.now() - (p.created_at or cutoff)).days
            score += max(0, 7 - age_days) * 0.3

            # Boost bookmarked
            if p.bookmarked:
                score += 3.0

            scored.append((score, p))

        scored.sort(key=lambda x: x[0], reverse=True)
        return [p.to_dict() for _, p in scored[:limit]]

    @staticmethod
    def record_interaction(
        db: Session,
        paper_id: str,
        interaction_type: str,
    ) -> dict:
        """Record a user interaction."""
        interaction = UserInteraction(
            paper_id=paper_id,
            interaction_type=interaction_type,
        )
        db.add(interaction)
        db.commit()
        db.refresh(interaction)

        # Update paper flags for like/bookmark
        if interaction_type in ("like", "bookmark", "dismiss"):
            paper = db.query(Paper).filter(Paper.id == paper_id).first()
            if paper:
                if interaction_type == "like":
                    paper.liked = not paper.liked
                elif interaction_type == "bookmark":
                    paper.bookmarked = not paper.bookmarked
                elif interaction_type == "dismiss":
                    paper.liked = False
                    paper.bookmarked = False
                db.commit()

        return interaction.to_dict()
