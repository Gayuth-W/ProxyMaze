"""GET /overview — aggregated stats for the dashboard landing page."""

from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..auth import require_api_key
from ..db import get_db
from ..models import Finding, ProxyHealth, Source, Webhook
from ..schemas import FindingOut, NameValue, OverviewStats, TimePoint

router = APIRouter(prefix="/overview", tags=["overview"], dependencies=[Depends(require_api_key)])

SEVERITY_ORDER = ["critical", "high", "medium", "low"]


@router.get("", response_model=OverviewStats)
def overview(db: Session = Depends(get_db)) -> OverviewStats:
    now = datetime.now(timezone.utc)
    day_ago = now - timedelta(days=1)
    two_days_ago = now - timedelta(days=2)

    findings = db.scalars(select(Finding)).all()
    total = len(findings)

    def created(f: Finding) -> datetime:
        c = f.created_at
        return c if c.tzinfo else c.replace(tzinfo=timezone.utc)

    findings_today = sum(1 for f in findings if created(f) >= day_ago)
    findings_prev = sum(1 for f in findings if two_days_ago <= created(f) < day_ago)
    change = (
        round(100 * (findings_today - findings_prev) / findings_prev, 1)
        if findings_prev
        else 100.0 if findings_today else 0.0
    )

    critical_open = sum(1 for f in findings if f.severity == "critical")
    high_open = sum(1 for f in findings if f.severity == "high")

    sev_counts = Counter(f.severity for f in findings)
    by_severity = [NameValue(name=s, value=sev_counts.get(s, 0)) for s in SEVERITY_ORDER]

    src_counts = Counter(f.source for f in findings)
    by_source = [NameValue(name=k, value=v) for k, v in src_counts.most_common()]

    risk_counts = Counter(f.risk_type for f in findings)
    by_risk_type = [NameValue(name=k, value=v) for k, v in risk_counts.most_common()]

    # Findings over the last 14 days (UTC day buckets).
    buckets: dict[str, list[int]] = {}
    for i in range(13, -1, -1):
        day = (now - timedelta(days=i)).strftime("%Y-%m-%d")
        buckets[day] = [0, 0]  # [count, critical]
    for f in findings:
        day = created(f).strftime("%Y-%m-%d")
        if day in buckets:
            buckets[day][0] += 1
            if f.severity == "critical":
                buckets[day][1] += 1
    over_time = [TimePoint(date=d, count=c[0], critical=c[1]) for d, c in buckets.items()]

    sources = db.scalars(select(Source)).all()
    sources_online = sum(1 for s in sources if s.status == "online")
    last_crawl = max((s.last_crawled_at for s in sources if s.last_crawled_at), default=None)

    webhooks_active = db.scalar(
        select(func.count()).select_from(Webhook).where(Webhook.status == "active")
    ) or 0

    latest_proxy = db.scalar(select(ProxyHealth).order_by(ProxyHealth.timestamp.desc()).limit(1))
    proxy_success = latest_proxy.success_rate if latest_proxy else 0.0

    recent = sorted(findings, key=created, reverse=True)[:6]

    return OverviewStats(
        total_findings=total,
        findings_today=findings_today,
        findings_change_pct=change,
        critical_open=critical_open,
        high_open=high_open,
        sources_online=sources_online,
        sources_total=len(sources),
        proxy_success_rate=proxy_success,
        webhooks_active=webhooks_active,
        last_crawl_at=last_crawl,
        by_severity=by_severity,
        by_source=by_source,
        by_risk_type=by_risk_type,
        over_time=over_time,
        recent_findings=[FindingOut.model_validate(f) for f in recent],
    )
