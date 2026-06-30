"""``process_and_store`` — the single function the README points the scrapers at.

Per crawl it:
  1. extracts + applies the two-match rule (drops low-confidence items),
  2. deduplicates on ``source_url`` (UNIQUE constraint is the source of truth),
  3. inserts ``Finding`` rows,
  4. runs watchlist matching + webhook dispatch for new critical/high findings,
  5. writes one ``CrawlLog`` row,
  6. updates the ``Source`` health snapshot,
  7. writes one ``ProxyHealth`` snapshot.

The dashboard and REST API read exactly these tables, so a real crawl lights up
the UI with zero frontend changes.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .models import CrawlLog, Finding, ProxyHealth, Source
from .scraper import alerts
from .adapters.base import RawItem
from .extract import extract

UTC = timezone.utc


@dataclass
class CrawlMeta:
    """Network-level facts gathered by ``run.crawl_source`` for this crawl."""

    requests_total: int = 0
    requests_blocked: int = 0
    requests_retried: int = 0
    bandwidth_mb: float = 0.0
    latencies_ms: list[int] = field(default_factory=list)
    proxy_ip: str | None = None          # masked, optional
    proxy_mode: str = "per-request rotation"
    source_url: str = ""
    transport_error: str | None = None

    @property
    def avg_latency_ms(self) -> int:
        return round(sum(self.latencies_ms) / len(self.latencies_ms)) if self.latencies_ms else 0


@dataclass
class CrawlResult:
    source: str
    status: str                          # success | partial | failed
    records_found: int
    new_records: int
    duplicates: int
    low_confidence: int
    alerts_sent: int
    duration_ms: int
    error: str | None = None

    def as_dict(self) -> dict:
        return {
            "source": self.source, "status": self.status,
            "records_found": self.records_found, "new_records": self.new_records,
            "duplicates": self.duplicates, "low_confidence": self.low_confidence,
            "alerts_sent": self.alerts_sent, "duration_ms": self.duration_ms,
            "error": self.error,
        }


def process_and_store(
    db: Session,
    raw_items: list[RawItem],
    *,
    source: str,
    meta: CrawlMeta,
    duration_ms: int,
    deliver=None,
) -> CrawlResult:
    """Normalise + persist a batch of scraped items. Commits once at the end.

    ``deliver`` is an optional injectable POST callable (for tests); production
    uses the real httpx-based dispatcher inside ``alerts``.
    """
    new_records = duplicates = low_confidence = alerts_sent = 0
    now = datetime.now(UTC)

    for item in raw_items:
        ex = extract(item)

        # (1) two-match rule
        if not ex.is_confident:
            low_confidence += 1
            continue

        # (2) dedup — fast path check, UNIQUE constraint as the real guard
        exists = db.scalar(select(Finding.id).where(Finding.source_url == item.source_url))
        if exists is not None:
            duplicates += 1
            continue

        finding = Finding(
            title=ex.title,
            vendor=ex.vendor,
            product=ex.product,
            version_pattern=ex.version_pattern,
            risk_type=ex.risk_type,
            severity=ex.severity,
            source=source,
            source_url=item.source_url,
            cve=ex.cve,
            summary=ex.summary,
            match_count=ex.match_count,
            published_at=item.published_at or now,
        )

        # Per-row savepoint so a racing duplicate can't poison the whole batch.
        try:
            with db.begin_nested():
                db.add(finding)
                db.flush()
        except IntegrityError:
            db.rollback()
            duplicates += 1
            continue

        new_records += 1

        # (4) alert on new critical/high findings that match a watchlist
        if finding.severity in ("critical", "high"):
            alerts_sent += alerts.process_new_finding(db, finding, deliver=deliver)

    # (3) status from network + yield
    status = _status(meta, records=len(raw_items), new=new_records)

    # (5) crawl log
    db.add(CrawlLog(
        source=source,
        status=status,
        records_found=len(raw_items),
        new_records=new_records,
        duration_ms=duration_ms,
        proxy_ip=meta.proxy_ip,
        error_message=meta.transport_error,
        timestamp=now,
    ))

    # (6) source health
    _upsert_source(db, source, meta, found=len(raw_items), new=new_records,
                   status=status, when=now)

    # (7) proxy-health snapshot
    succeeded = max(meta.requests_total - meta.requests_blocked, 0)
    db.add(ProxyHealth(
        timestamp=now,
        pool="Torch Labs Standard Residential",
        success_rate=round(100 * succeeded / meta.requests_total, 1) if meta.requests_total else 0.0,
        requests_total=meta.requests_total,
        requests_blocked=meta.requests_blocked,
        requests_retried=meta.requests_retried,
        active_ips=1 if meta.proxy_mode.startswith("sticky") else max(meta.requests_total - meta.requests_blocked, 0),
        avg_latency_ms=meta.avg_latency_ms,
        bandwidth_mb=round(meta.bandwidth_mb, 3),
    ))

    db.commit()

    return CrawlResult(
        source=source, status=status, records_found=len(raw_items),
        new_records=new_records, duplicates=duplicates, low_confidence=low_confidence,
        alerts_sent=alerts_sent, duration_ms=duration_ms, error=meta.transport_error,
    )


def _status(meta: CrawlMeta, *, records: int, new: int) -> str:
    if meta.transport_error and records == 0:
        return "failed"
    if meta.requests_blocked and records == 0:
        return "failed"
    if meta.requests_blocked or meta.requests_retried:
        return "partial"
    return "success"


def _upsert_source(db: Session, name: str, meta: CrawlMeta, *, found: int, new: int,
                   status: str, when: datetime) -> None:
    src = db.scalar(select(Source).where(Source.name == name))
    src_status = {"success": "online", "partial": "degraded", "failed": "offline"}[status]
    if src is None:
        db.add(Source(
            name=name, url=meta.source_url or "", status=src_status,
            proxy_mode=meta.proxy_mode, last_crawled_at=when, records_found=found,
            total_records=new, avg_latency_ms=meta.avg_latency_ms,
            error_message=meta.transport_error,
        ))
        return
    src.status = src_status
    src.proxy_mode = meta.proxy_mode
    src.last_crawled_at = when
    src.records_found = found
    src.total_records = (src.total_records or 0) + new
    src.avg_latency_ms = meta.avg_latency_ms
    src.error_message = meta.transport_error
