"""GET /proxy-health — residential proxy pool health summary + series."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..auth import require_api_key
from ..db import get_db
from ..models import ProxyHealth
from ..schemas import ProxyHealthOut, ProxyHealthSummary

router = APIRouter(prefix="/proxy-health", tags=["proxy"], dependencies=[Depends(require_api_key)])


@router.get("", response_model=ProxyHealthSummary)
def proxy_health(db: Session = Depends(get_db)) -> ProxyHealthSummary:
    rows = db.scalars(select(ProxyHealth).order_by(ProxyHealth.timestamp.asc())).all()
    series = [ProxyHealthOut.model_validate(r) for r in rows]

    if not rows:
        return ProxyHealthSummary(
            pool="Torch Labs Standard Residential",
            success_rate=0.0, requests_total=0, requests_blocked=0,
            requests_retried=0, active_ips=0, bandwidth_mb=0.0, avg_latency_ms=0, series=[],
        )

    total = sum(r.requests_total for r in rows)
    blocked = sum(r.requests_blocked for r in rows)
    retried = sum(r.requests_retried for r in rows)
    latest = rows[-1]
    return ProxyHealthSummary(
        pool=latest.pool,
        success_rate=round(100 * (total - blocked) / total, 1) if total else 0.0,
        requests_total=total,
        requests_blocked=blocked,
        requests_retried=retried,
        active_ips=latest.active_ips,
        bandwidth_mb=round(sum(r.bandwidth_mb for r in rows), 1),
        avg_latency_ms=round(sum(r.avg_latency_ms for r in rows) / len(rows)),
        series=series,
    )
