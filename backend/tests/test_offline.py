"""Offline pipeline tests — no network, no proxy required.

Covers the parts that don't depend on live HTML:
  * proxy URL construction (rotating vs sticky, session ids)
  * extraction + two-match rule (real-shaped text vs junk)
  * process_and_store end-to-end on in-memory SQLite (insert, dedup, low-confidence,
    crawl log, proxy health, source upsert)
  * watchlist matching + webhook dispatch with a captured (fake) deliver

The live adapter selectors are the only unverified surface; everything here is
deterministic and runs in CI.
"""

from __future__ import annotations

import os

os.environ.setdefault("TORCH_PROXY_HOST", "gw.example.test")
os.environ.setdefault("TORCH_PROXY_PORT", "7000")
os.environ.setdefault("TORCH_PROXY_USERNAME", "subuser1")
os.environ.setdefault("TORCH_PROXY_PASSWORD", "secret-country-us_streaming-1")
os.environ.setdefault("TORCH_STICKY_PASSWORD_TEMPLATE", "secret-country-us_session-{sid}_lifetime-1h_streaming-1")
os.environ.setdefault("TORCH_PROXY_COUNTRY", "")  # keep URLs simple for assertions
os.environ.setdefault("SCRAPER_MIN_DELAY_MS", "0")

from datetime import datetime, timezone

from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app.db import Base
from app.models import CrawlLog, Finding, ProxyHealth, Source, Watchlist, Webhook
from app.adapters.base import RawItem
from app.extract import extract
from app.scraper.proxy import ProxyClient
from app.store import CrawlMeta, process_and_store

UTC = timezone.utc


def _session():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine)()


# --------------------------------------------------------------------------- #
def test_proxy_url_modes():
    cfg_client = ProxyClient()
    rotating = cfg_client.proxy_url()
    sid = ProxyClient.new_session_id()
    sticky = cfg_client.proxy_url(sid)

    # Flags live in the password; username stays the plain sub-user.
    assert rotating != sticky
    assert "session" not in rotating            # rotating has no session token
    assert f"session-{sid}" in sticky           # sticky injects the session id
    assert sticky.startswith("http://subuser1:")
    assert rotating == "http://subuser1:secret-country-us_streaming-1@gw.example.test:7000"
    assert ProxyClient.new_session_id() != ProxyClient.new_session_id()


def test_extract_two_match_rule():
    good = extract(RawItem(
        source="Exploit-DB",
        source_url="https://www.exploit-db.com/exploits/50001",
        title="Apache Struts2 OGNL injection leading to unauthenticated RCE",
        body="Affects Apache Struts2 < 2.5.33. Unauthenticated remote code execution. CVE-2026-0411.",
    ))
    assert good.is_confident
    assert good.vendor == "Apache"
    assert good.risk_type == "RCE"
    assert good.version_pattern  # a version was found
    assert good.cve == "CVE-2026-0411"
    assert good.severity == "critical"  # RCE + unauthenticated
    assert good.match_count >= 2

    junk = extract(RawItem(
        source="Exploit-DB", source_url="https://x/y/1",
        title="Weekly newsletter and community update", body="No products or versions here.",
    ))
    assert not junk.is_confident
    assert junk.match_count < 2


def test_process_and_store_full_chain():
    db = _session()
    now = datetime.now(UTC)
    items = [
        RawItem("Exploit-DB", "https://edb/exploits/1",
                "Fortinet FortiOS SSL-VPN heap overflow pre-auth RCE",
                "Fortinet FortiOS 7.0.0 - 7.0.14 pre-auth remote code execution. CVE-2026-0118."),
        RawItem("Exploit-DB", "https://edb/exploits/2",
                "GitLab account takeover via password reset poisoning",
                "GitLab 16.0 - 16.11.1 authentication bypass / account takeover. CVE-2026-0455."),
        RawItem("Exploit-DB", "https://edb/exploits/1",  # duplicate source_url
                "Fortinet FortiOS SSL-VPN heap overflow pre-auth RCE",
                "duplicate of the first"),
        RawItem("Exploit-DB", "https://edb/exploits/3",
                "Community changelog", "nothing matchable here"),  # low confidence
    ]
    meta = CrawlMeta(requests_total=4, requests_blocked=1, requests_retried=1,
                     bandwidth_mb=2.5, latencies_ms=[2100, 2600, 1900],
                     proxy_ip="203.0.124.x", proxy_mode="per-request rotation",
                     source_url="https://www.exploit-db.com")

    result = process_and_store(db, items, source="Exploit-DB", meta=meta, duration_ms=4200)

    assert result.new_records == 2
    assert result.duplicates == 1
    assert result.low_confidence == 1
    assert db.scalar(select(Finding).where(Finding.cve == "CVE-2026-0118")) is not None
    assert db.query(Finding).count() == 2

    log = db.scalar(select(CrawlLog))
    assert log is not None and log.source == "Exploit-DB"
    assert log.new_records == 2 and log.records_found == 4
    assert log.status == "partial"  # had a block/retry

    ph = db.scalar(select(ProxyHealth))
    assert ph is not None and ph.requests_total == 4 and ph.requests_blocked == 1
    assert ph.success_rate == 75.0

    src = db.scalar(select(Source).where(Source.name == "Exploit-DB"))
    assert src is not None and src.total_records == 2 and src.status == "degraded"


def test_watchlist_match_and_dispatch():
    db = _session()
    db.add(Watchlist(name="Apache stack", vendor="Apache", product=None,
                     version_pattern=None, risk_keywords="RCE,injection", status="active",
                     match_count=0))
    db.add(Webhook(name="SOC Slack", url="https://hooks.slack.com/x", type="slack",
                   events="critical,high", status="active", deliveries_total=0))
    db.add(Webhook(name="Paused relay", url="https://x", type="custom",
                   events="critical", status="paused", deliveries_total=0))
    db.commit()

    captured: list[tuple[str, dict]] = []

    def fake_deliver(webhook, payload):
        captured.append((webhook.type, payload))
        return True, None

    item = RawItem("Exploit-DB", "https://edb/exploits/99",
                   "Apache OFBiz screen rendering RCE",
                   "Apache OFBiz < 18.12.14 unauthenticated remote code execution. CVE-2026-2511.")
    meta = CrawlMeta(requests_total=1, bandwidth_mb=0.4, latencies_ms=[2000],
                     proxy_mode="per-request rotation")

    result = process_and_store(db, [item], source="Exploit-DB", meta=meta,
                               duration_ms=2000, deliver=fake_deliver)

    assert result.new_records == 1
    assert result.alerts_sent == 1                 # only the active Slack hook
    assert len(captured) == 1 and captured[0][0] == "slack"
    assert "OFBiz" in captured[0][1]["text"]

    wl = db.scalar(select(Watchlist).where(Watchlist.name == "Apache stack"))
    assert wl.match_count == 1 and wl.last_matched_at is not None

    wh = db.scalar(select(Webhook).where(Webhook.name == "SOC Slack"))
    assert wh.deliveries_total == 1 and wh.last_delivery_status == "success"


if __name__ == "__main__":
    # Allow `python -m tests.test_offline` without pytest installed.
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for fn in fns:
        fn()
        print(f"✓ {fn.__name__}")
    print(f"\n{len(fns)} offline tests passed.")
