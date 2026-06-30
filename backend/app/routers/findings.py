"""GET /findings — the main threat feed, with filters and pagination."""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from ..auth import require_api_key
from ..db import get_db
from ..models import Finding
from ..schemas import FindingOut, FindingPage

router = APIRouter(prefix="/findings", tags=["findings"], dependencies=[Depends(require_api_key)])


@router.get("", response_model=FindingPage)
def list_findings(
    db: Session = Depends(get_db),
    software: str | None = Query(None, description="Match vendor/product/title substring"),
    risk: str | None = Query(None, description="Filter by risk_type"),
    severity: str | None = Query(None, description="critical|high|medium|low"),
    source: str | None = Query(None, description="Exploit-DB|AttackerKB|PacketStorm"),
    since: datetime | None = Query(None, description="Only findings created at/after this time"),
    q: str | None = Query(None, description="Free-text search across title/vendor/product/cve"),
    limit: int = Query(25, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> FindingPage:
    stmt = select(Finding)

    if software:
        like = f"%{software}%"
        stmt = stmt.where(or_(Finding.vendor.ilike(like), Finding.product.ilike(like), Finding.title.ilike(like)))
    if risk:
        stmt = stmt.where(Finding.risk_type == risk)
    if severity:
        stmt = stmt.where(Finding.severity == severity)
    if source:
        stmt = stmt.where(Finding.source == source)
    if since:
        stmt = stmt.where(Finding.created_at >= since)
    if q:
        like = f"%{q}%"
        stmt = stmt.where(
            or_(
                Finding.title.ilike(like),
                Finding.vendor.ilike(like),
                Finding.product.ilike(like),
                Finding.cve.ilike(like),
            )
        )

    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = db.scalars(
        stmt.order_by(Finding.created_at.desc()).limit(limit).offset(offset)
    ).all()

    return FindingPage(
        items=[FindingOut.model_validate(r) for r in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/{finding_id}", response_model=FindingOut)
def get_finding(finding_id: int, db: Session = Depends(get_db)) -> FindingOut:
    row = db.get(Finding, finding_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Finding not found")
    return FindingOut.model_validate(row)
