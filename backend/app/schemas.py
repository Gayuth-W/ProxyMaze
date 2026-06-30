"""Pydantic schemas — the request/response contract shared with the dashboard."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# --------------------------------------------------------------------------- #
# Findings
# --------------------------------------------------------------------------- #
class FindingOut(ORMModel):
    id: int
    title: str
    vendor: str
    product: str
    version_pattern: str
    risk_type: str
    severity: str
    source: str
    source_url: str
    cve: str | None
    summary: str
    match_count: int
    published_at: datetime
    created_at: datetime


class FindingPage(BaseModel):
    items: list[FindingOut]
    total: int
    limit: int
    offset: int


# --------------------------------------------------------------------------- #
# Watchlists
# --------------------------------------------------------------------------- #
class WatchlistBase(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    vendor: str = Field(min_length=1, max_length=120)
    product: str | None = None
    version_pattern: str | None = None
    risk_keywords: str | None = None
    status: str = "active"


class WatchlistCreate(WatchlistBase):
    pass


class WatchlistUpdate(BaseModel):
    name: str | None = None
    vendor: str | None = None
    product: str | None = None
    version_pattern: str | None = None
    risk_keywords: str | None = None
    status: str | None = None


class WatchlistOut(ORMModel):
    id: int
    name: str
    vendor: str
    product: str | None
    version_pattern: str | None
    risk_keywords: str | None
    status: str
    match_count: int
    last_matched_at: datetime | None
    created_at: datetime


# --------------------------------------------------------------------------- #
# Sources
# --------------------------------------------------------------------------- #
class SourceOut(ORMModel):
    id: int
    name: str
    url: str
    status: str
    proxy_mode: str
    last_crawled_at: datetime | None
    records_found: int
    total_records: int
    avg_latency_ms: int
    error_message: str | None


class CrawlLogOut(ORMModel):
    id: int
    source: str
    status: str
    records_found: int
    new_records: int
    duration_ms: int
    proxy_ip: str | None
    error_message: str | None
    timestamp: datetime


# --------------------------------------------------------------------------- #
# Webhooks
# --------------------------------------------------------------------------- #
class WebhookBase(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    url: str = Field(min_length=1, max_length=500)
    type: str = "slack"
    events: str = "critical,high"
    status: str = "active"


class WebhookCreate(WebhookBase):
    pass


class WebhookOut(ORMModel):
    id: int
    name: str
    url: str
    type: str
    events: str
    status: str
    last_delivery_at: datetime | None
    last_delivery_status: str | None
    deliveries_total: int
    created_at: datetime


class WebhookTestResult(BaseModel):
    ok: bool
    message: str
    delivered_at: datetime


# --------------------------------------------------------------------------- #
# Proxy health
# --------------------------------------------------------------------------- #
class ProxyHealthOut(ORMModel):
    id: int
    timestamp: datetime
    pool: str
    success_rate: float
    requests_total: int
    requests_blocked: int
    requests_retried: int
    active_ips: int
    avg_latency_ms: int
    bandwidth_mb: float


class ProxyHealthSummary(BaseModel):
    pool: str
    success_rate: float
    requests_total: int
    requests_blocked: int
    requests_retried: int
    active_ips: int
    bandwidth_mb: float
    avg_latency_ms: int
    series: list[ProxyHealthOut]


# --------------------------------------------------------------------------- #
# Overview (dashboard landing)
# --------------------------------------------------------------------------- #
class NameValue(BaseModel):
    name: str
    value: int


class TimePoint(BaseModel):
    date: str
    count: int
    critical: int


class OverviewStats(BaseModel):
    total_findings: int
    findings_today: int
    findings_change_pct: float
    critical_open: int
    high_open: int
    sources_online: int
    sources_total: int
    proxy_success_rate: float
    webhooks_active: int
    last_crawl_at: datetime | None
    by_severity: list[NameValue]
    by_source: list[NameValue]
    by_risk_type: list[NameValue]
    over_time: list[TimePoint]
    recent_findings: list[FindingOut]
