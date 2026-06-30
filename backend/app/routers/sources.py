"""GET /sources and recent crawl activity."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..auth import require_api_key
from ..db import get_db
from ..models import CrawlLog, Source
from ..schemas import CrawlLogOut, SourceOut

router = APIRouter(prefix="/sources", tags=["sources"], dependencies=[Depends(require_api_key)])


@router.get("", response_model=list[SourceOut])
def list_sources(db: Session = Depends(get_db)) -> list[SourceOut]:
    rows = db.scalars(select(Source).order_by(Source.name)).all()
    return [SourceOut.model_validate(r) for r in rows]


@router.get("/crawl-logs", response_model=list[CrawlLogOut])
def crawl_logs(
    db: Session = Depends(get_db),
    source: str | None = Query(None),
    limit: int = Query(40, ge=1, le=200),
) -> list[CrawlLogOut]:
    stmt = select(CrawlLog).order_by(CrawlLog.timestamp.desc()).limit(limit)
    if source:
        stmt = stmt.where(CrawlLog.source == source)
    rows = db.scalars(stmt).all()
    return [CrawlLogOut.model_validate(r) for r in rows]
