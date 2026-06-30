"""Watchlist matching and webhook delivery.

When a new finding matches an analyst watchlist, fire every active webhook whose
``events`` includes the finding's severity. Three payload shapes:

  * **slack**     -> {"text": "..."} (Incoming Webhook)
  * **pagerduty** -> Events API v2 trigger
  * **custom**    -> the normalised finding JSON

``deliver`` is injectable so tests can capture payloads without real HTTP; in
production it defaults to a short-lived httpx POST.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Callable

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Finding, Watchlist, Webhook

UTC = timezone.utc

# A deliver callable: (webhook, payload) -> (ok, error_or_None)
Deliver = Callable[[Webhook, dict], "tuple[bool, str | None]"]


# --------------------------------------------------------------------------- #
# Watchlist matching
# --------------------------------------------------------------------------- #
def match_watchlists(db: Session, finding: Finding) -> list[Watchlist]:
    """Return active watchlists this finding matches, bumping their counters."""
    matches: list[Watchlist] = []
    watchlists = db.scalars(select(Watchlist).where(Watchlist.status == "active")).all()
    hay = f"{finding.title} {finding.product} {finding.risk_type}".lower()
    for wl in watchlists:
        if wl.vendor and wl.vendor.lower() not in finding.vendor.lower():
            continue
        if wl.product and wl.product.lower() not in (finding.product or "").lower():
            continue
        if wl.risk_keywords:
            kws = [k.strip().lower() for k in wl.risk_keywords.split(",") if k.strip()]
            if kws and not any(k in hay for k in kws):
                continue
        matches.append(wl)
        wl.match_count = (wl.match_count or 0) + 1
        wl.last_matched_at = datetime.now(UTC)
    return matches


# --------------------------------------------------------------------------- #
# Payload builders
# --------------------------------------------------------------------------- #
def build_payload(finding: Finding, wtype: str) -> dict:
    cve = finding.cve or "no CVE yet"
    headline = f"[{finding.severity.upper()}] {finding.title}"
    line = (f"{finding.vendor} {finding.product} {finding.version_pattern} — "
            f"{finding.risk_type} ({cve})\nSource: {finding.source} · {finding.source_url}")

    if wtype == "slack":
        return {"text": f":rotating_light: *{headline}*\n{line}"}

    if wtype == "pagerduty":
        return {
            "event_action": "trigger",
            "payload": {
                "summary": headline,
                "severity": "critical" if finding.severity == "critical" else "error",
                "source": finding.source,
                "custom_details": {
                    "vendor": finding.vendor, "product": finding.product,
                    "version": finding.version_pattern, "risk_type": finding.risk_type,
                    "cve": finding.cve, "url": finding.source_url,
                },
            },
        }

    # custom / SIEM ingest — the normalised finding record
    return {
        "id": finding.id, "title": finding.title, "vendor": finding.vendor,
        "product": finding.product, "version_pattern": finding.version_pattern,
        "risk_type": finding.risk_type, "severity": finding.severity,
        "source": finding.source, "source_url": finding.source_url, "cve": finding.cve,
        "summary": finding.summary,
        "published_at": finding.published_at.isoformat() if finding.published_at else None,
    }


# --------------------------------------------------------------------------- #
# Delivery
# --------------------------------------------------------------------------- #
def _http_deliver(webhook: Webhook, payload: dict) -> tuple[bool, str | None]:
    body = dict(payload)
    if webhook.type == "pagerduty":
        # PagerDuty needs the integration/routing key. Convention: store it on the
        # webhook URL as ...?routing_key=XXXX, or set it server-side. Keep simple:
        body.setdefault("routing_key", webhook.url.split("routing_key=")[-1]
                        if "routing_key=" in webhook.url else "")
        target = "https://events.pagerduty.com/v2/enqueue"
    else:
        target = webhook.url
    try:
        with httpx.Client(timeout=10.0) as client:
            r = client.post(target, json=body)
        ok = 200 <= r.status_code < 300
        return ok, None if ok else f"HTTP {r.status_code}"
    except httpx.HTTPError as e:
        return False, f"{type(e).__name__}: {e}"


def _events_of(webhook: Webhook) -> set[str]:
    return {e.strip().lower() for e in (webhook.events or "").split(",") if e.strip()}


def dispatch(db: Session, finding: Finding, *, deliver: Deliver | None = None) -> int:
    """Send ``finding`` to every active webhook subscribed to its severity."""
    deliver = deliver or _http_deliver
    sent = 0
    webhooks = db.scalars(select(Webhook).where(Webhook.status.in_(("active", "failing")))).all()
    for wh in webhooks:
        if wh.status == "paused":
            continue
        if finding.severity not in _events_of(wh):
            continue
        ok, err = deliver(wh, build_payload(finding, wh.type))
        wh.last_delivery_at = datetime.now(UTC)
        wh.last_delivery_status = "success" if ok else "failed"
        wh.deliveries_total = (wh.deliveries_total or 0) + 1
        wh.status = "active" if ok else "failing"
        if ok:
            sent += 1
    return sent


def process_new_finding(db: Session, finding: Finding, *, deliver: Deliver | None = None) -> int:
    """Match watchlists; if any match, dispatch webhooks. Returns # delivered."""
    matches = match_watchlists(db, finding)
    if not matches:
        return 0
    return dispatch(db, finding, deliver=deliver)


# --------------------------------------------------------------------------- #
# Used by the /webhooks/{id}/test endpoint so "Test" actually sends.
# --------------------------------------------------------------------------- #
def send_test(db: Session, webhook: Webhook, *, deliver: Deliver | None = None) -> tuple[bool, str | None]:
    deliver = deliver or _http_deliver
    synthetic = Finding(
        id=0, title="Watch Tower test alert", vendor="WatchTower", product="Self-test",
        version_pattern="n/a", risk_type="RCE", severity="critical", source="WatchTower",
        source_url="https://watchtower.local/test", cve=None,
        summary="Synthetic alert confirming this destination is reachable.",
        published_at=datetime.now(UTC),
    )
    ok, err = deliver(webhook, build_payload(synthetic, webhook.type))
    webhook.last_delivery_at = datetime.now(UTC)
    webhook.last_delivery_status = "success" if ok else "failed"
    webhook.deliveries_total = (webhook.deliveries_total or 0) + 1
    webhook.status = "active" if ok else "failing"
    return ok, err
