"""SQLAlchemy ORM models — the four core tables plus webhooks & proxy health.

Mirrors the data contract from the architecture doc:
    findings, watchlists, sources, crawl_logs (+ webhooks, proxy_health)
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Float, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base


class Finding(Base):
    """A normalised exploit / vulnerability record extracted from a source."""

    __tablename__ = "findings"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(300))
    vendor: Mapped[str] = mapped_column(String(120), index=True)
    product: Mapped[str] = mapped_column(String(160), index=True)
    version_pattern: Mapped[str] = mapped_column(String(120))
    risk_type: Mapped[str] = mapped_column(String(60), index=True)
    severity: Mapped[str] = mapped_column(String(20), index=True)  # critical/high/medium/low
    source: Mapped[str] = mapped_column(String(60), index=True)
    # Unique source URL is the deduplication key (UNIQUE constraint).
    source_url: Mapped[str] = mapped_column(String(500), unique=True)
    cve: Mapped[str | None] = mapped_column(String(40), nullable=True, index=True)
    summary: Mapped[str] = mapped_column(Text, default="")
    # How many distinct regex patterns matched — two-match rule requires >= 2.
    match_count: Mapped[int] = mapped_column(Integer, default=2)
    published_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class Watchlist(Base):
    """An analyst-configured watch over a vendor / product / version range."""

    __tablename__ = "watchlists"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(160))
    vendor: Mapped[str] = mapped_column(String(120))
    product: Mapped[str | None] = mapped_column(String(160), nullable=True)
    version_pattern: Mapped[str | None] = mapped_column(String(120), nullable=True)
    risk_keywords: Mapped[str | None] = mapped_column(String(240), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="active")  # active/paused
    match_count: Mapped[int] = mapped_column(Integer, default=0)
    last_matched_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class Source(Base):
    """A monitored external source and its current health snapshot."""

    __tablename__ = "sources"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(60), unique=True)
    url: Mapped[str] = mapped_column(String(300))
    status: Mapped[str] = mapped_column(String(20), default="online")  # online/degraded/offline
    proxy_mode: Mapped[str] = mapped_column(String(40))  # per-request / sticky session
    last_crawled_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    records_found: Mapped[int] = mapped_column(Integer, default=0)  # last crawl
    total_records: Mapped[int] = mapped_column(Integer, default=0)
    avg_latency_ms: Mapped[int] = mapped_column(Integer, default=0)
    error_message: Mapped[str | None] = mapped_column(String(300), nullable=True)


class CrawlLog(Base):
    """One row per crawl attempt against a source."""

    __tablename__ = "crawl_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    source: Mapped[str] = mapped_column(String(60), index=True)
    status: Mapped[str] = mapped_column(String(20))  # success/partial/failed
    records_found: Mapped[int] = mapped_column(Integer, default=0)
    new_records: Mapped[int] = mapped_column(Integer, default=0)
    duration_ms: Mapped[int] = mapped_column(Integer, default=0)
    proxy_ip: Mapped[str | None] = mapped_column(String(40), nullable=True)  # masked
    error_message: Mapped[str | None] = mapped_column(String(300), nullable=True)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class Webhook(Base):
    """A configured alert destination (Slack / PagerDuty / custom)."""

    __tablename__ = "webhooks"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(160))
    url: Mapped[str] = mapped_column(String(500))
    type: Mapped[str] = mapped_column(String(20))  # slack/pagerduty/custom
    events: Mapped[str] = mapped_column(String(120), default="critical,high")
    status: Mapped[str] = mapped_column(String(20), default="active")  # active/failing/paused
    last_delivery_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    last_delivery_status: Mapped[str | None] = mapped_column(String(20), nullable=True)
    deliveries_total: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class ProxyHealth(Base):
    """A point-in-time snapshot of residential proxy pool health."""

    __tablename__ = "proxy_health"

    id: Mapped[int] = mapped_column(primary_key=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    pool: Mapped[str] = mapped_column(String(80), default="Torch Labs Standard Residential")
    success_rate: Mapped[float] = mapped_column(Float, default=0.0)  # 0-100
    requests_total: Mapped[int] = mapped_column(Integer, default=0)
    requests_blocked: Mapped[int] = mapped_column(Integer, default=0)  # 403/429
    requests_retried: Mapped[int] = mapped_column(Integer, default=0)
    active_ips: Mapped[int] = mapped_column(Integer, default=0)
    avg_latency_ms: Mapped[int] = mapped_column(Integer, default=0)
    bandwidth_mb: Mapped[float] = mapped_column(Float, default=0.0)
