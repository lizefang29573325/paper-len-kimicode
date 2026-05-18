"""Paper CRUD, search, and ArXiv crawling services."""
from __future__ import annotations

import json
import os
import re
import subprocess
from datetime import date, datetime
from pathlib import Path
from typing import Optional

import arxiv
from sqlalchemy.orm import Session

from database import get_db
from models.db_models import Paper

PROJECT_DIR = Path(__file__).parent.parent.parent
STORAGE_DIR = PROJECT_DIR / "storage"
PAPERS_DIR = STORAGE_DIR / "papers"
PAPERS_DIR.mkdir(parents=True, exist_ok=True)


class PaperService:
    """Service for paper metadata management and ArXiv operations."""

    @staticmethod
    def list_papers(
        db: Session,
        search: str = "",
        categories: list[str] | None = None,
        liked_only: bool = False,
        bookmarked_only: bool = False,
        recent_days: int | None = None,
        limit: int = 100,
    ) -> list[dict]:
        query = db.query(Paper)

        if liked_only:
            query = query.filter(Paper.liked == True)
        if bookmarked_only:
            query = query.filter(Paper.bookmarked == True)
        if recent_days:
            from datetime import timedelta
            cutoff = datetime.now() - timedelta(days=recent_days)
            query = query.filter(Paper.created_at >= cutoff)
        if categories:
            # Simple substring match on serialized JSON categories
            cat_filters = [Paper.categories.contains(c) for c in categories]
            from sqlalchemy import or_
            query = query.filter(or_(*cat_filters))
        if search.strip():
            term = f"%{search.strip()}%"
            query = query.filter(
                Paper.title.ilike(term)
                | Paper.abstract.ilike(term)
                | Paper.authors.ilike(term)
            )

        papers = query.order_by(Paper.created_at.desc()).limit(limit).all()
        return [p.to_dict() for p in papers]

    @staticmethod
    def get_paper(db: Session, paper_id: str) -> Optional[dict]:
        p = db.query(Paper).filter(Paper.id == paper_id).first()
        return p.to_dict() if p else None

    @staticmethod
    def add_paper(
        db: Session,
        paper_id: str,
        title: str,
        abstract: str = "",
        authors: list[str] | None = None,
        categories: list[str] | None = None,
        source_url: str = "",
        pdf_path: str | None = None,
        published_at: date | None = None,
    ) -> dict:
        existing = db.query(Paper).filter(Paper.id == paper_id).first()
        if existing:
            return existing.to_dict()

        paper = Paper(
            id=paper_id,
            title=title,
            abstract=abstract,
            authors=json.dumps(authors or [], ensure_ascii=False),
            categories=json.dumps(categories or [], ensure_ascii=False),
            source_url=source_url,
            pdf_path=pdf_path,
            published_at=published_at,
        )
        db.add(paper)
        db.commit()
        db.refresh(paper)
        return paper.to_dict()

    @staticmethod
    def update_paper(
        db: Session,
        paper_id: str,
        liked: bool | None = None,
        bookmarked: bool | None = None,
    ) -> Optional[dict]:
        paper = db.query(Paper).filter(Paper.id == paper_id).first()
        if not paper:
            return None
        if liked is not None:
            paper.liked = liked
        if bookmarked is not None:
            paper.bookmarked = bookmarked
        db.commit()
        db.refresh(paper)
        return paper.to_dict()

    @staticmethod
    def delete_paper(db: Session, paper_id: str) -> bool:
        paper = db.query(Paper).filter(Paper.id == paper_id).first()
        if not paper:
            return False
        db.delete(paper)
        db.commit()
        return True

    @staticmethod
    def increment_view(db: Session, paper_id: str) -> None:
        paper = db.query(Paper).filter(Paper.id == paper_id).first()
        if paper:
            paper.view_count = (paper.view_count or 0) + 1
            db.commit()

    # ── ArXiv operations ────────────────────────────────────────────────

    @staticmethod
    def download_arxiv_pdf(arxiv_id: str) -> tuple[str, str] | None:
        """Download PDF from arXiv. Returns (title, pdf_path) or None."""
        try:
            search = arxiv.Search(id_list=[arxiv_id])
            paper = next(search.results())
            safe_title = re.sub(r'[<>:"/\\|?*]', '_', paper.title)[:100]
            filename = f"{safe_title}.pdf"
            pdf_path = PAPERS_DIR / filename
            paper.download_pdf(dirpath=str(PAPERS_DIR), filename=filename)
            return paper.title, str(pdf_path)
        except Exception as e:
            print(f"[ArXiv] Download failed for {arxiv_id}: {e}")
            return None

    @staticmethod
    def crawl_arxiv(
        db: Session,
        categories: list[str] | None = None,
        max_results: int = 20,
    ) -> list[dict]:
        """Fetch recent papers from arXiv and store metadata."""
        if not categories:
            categories = ["cs.AI", "cs.LG", "cs.CL", "cs.CV"]

        query = " OR ".join(f"cat:{c}" for c in categories)
        client = arxiv.Client()
        search = arxiv.Search(
            query=query,
            max_results=max_results,
            sort_by=arxiv.SortCriterion.SubmittedDate,
        )

        added = []
        for result in client.results(search):
            paper_id = result.entry_id.split("/")[-1].split("v")[0]
            existing = db.query(Paper).filter(Paper.id == paper_id).first()
            if existing:
                continue

            paper = Paper(
                id=paper_id,
                title=result.title,
                abstract=result.summary,
                authors=json.dumps([str(a) for a in result.authors], ensure_ascii=False),
                categories=json.dumps(result.categories, ensure_ascii=False),
                source_url=result.pdf_url,
                published_at=result.published.date() if result.published else None,
            )
            db.add(paper)
            added.append(paper)

        db.commit()
        return [p.to_dict() for p in added]

    @staticmethod
    def import_paper_from_arxiv(db: Session, arxiv_id: str) -> dict | None:
        """Import a single paper from arXiv by ID."""
        try:
            client = arxiv.Client()
            search = arxiv.Search(id_list=[arxiv_id])
            result = next(client.results(search))
            paper_id = result.entry_id.split("/")[-1].split("v")[0]

            existing = db.query(Paper).filter(Paper.id == paper_id).first()
            if existing:
                return existing.to_dict()

            # Download PDF
            title, pdf_path = PaperService.download_arxiv_pdf(paper_id) or (result.title, None)

            paper = Paper(
                id=paper_id,
                title=result.title,
                abstract=result.summary,
                authors=json.dumps([str(a) for a in result.authors], ensure_ascii=False),
                categories=json.dumps(result.categories, ensure_ascii=False),
                source_url=result.pdf_url,
                pdf_path=pdf_path,
                published_at=result.published.date() if result.published else None,
            )
            db.add(paper)
            db.commit()
            db.refresh(paper)
            return paper.to_dict()
        except Exception as e:
            print(f"[ArXiv] Import failed for {arxiv_id}: {e}")
            return None
