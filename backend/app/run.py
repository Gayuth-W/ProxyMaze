"""Crawl orchestration.

``crawl_source`` runs one adapter end-to-end: build the right proxy client
(rotating vs sticky), discover URLs, fetch + parse each (respecting the page cap),
accumulate network metadata, then hand everything to ``process_and_store``.

Sticky sources (PacketStorm) hold one session id for the whole crawl. If a fetch
is blocked after its retries are exhausted, we mint a *new* sticky session once
and rebuild the client — the proposal's "new sticky session only if the existing
IP becomes unrecoverable". Rotating sources need no such handling: the gateway
already hands out a fresh IP on the next request.
"""

from __future__ import annotations

import time
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from .config import settings
from .adapters import REGISTRY
from .adapters.base import Adapter, RawItem
from .scraper.fetch import fetch_url, probe_exit_ip
from .scraper.proxy import ProxyClient, mask_ip
from .store import CrawlMeta, CrawlResult, process_and_store

UTC = timezone.utc


class ScraperDisabled(RuntimeError):
    pass


class _BulkDone(Exception):
    """Internal: signals a bulk-mode adapter finished; breaks to the finally cleanly."""


def crawl_source(db: Session, name: str, *, deliver=None) -> CrawlResult:
    if not settings.scraper_enabled:
        raise ScraperDisabled(
            "SCRAPER_ENABLED is false. Set it to true in .env to spend bandwidth and crawl."
        )
    adapter: Adapter | None = REGISTRY.get(name)
    if adapter is None:
        raise KeyError(f"Unknown source '{name}'. Known: {', '.join(REGISTRY)}")

    sticky = adapter.proxy_mode.startswith("sticky")
    proxy = ProxyClient()
    sid = ProxyClient.new_session_id() if sticky else None

    meta = CrawlMeta(proxy_mode=adapter.proxy_mode, source_url=adapter.base_url)
    items: list[RawItem] = []
    t0 = time.perf_counter()
    client = proxy.client(sid)
    rotated_once = False

    try:
        if settings.scraper_probe_ip:
            meta.proxy_ip = mask_ip(probe_exit_ip(client))

        # Bulk mode: adapter fetches a feed/file and returns many items in one shot
        # (e.g. the Exploit-DB CSV mirror). Skips the per-URL list_urls/parse loop.
        if hasattr(adapter, "crawl"):
            t_bulk = time.perf_counter()
            items = adapter.crawl(client)
            meta.requests_total += 1
            meta.latencies_ms.append(int((time.perf_counter() - t_bulk) * 1000))
            got_bytes = getattr(adapter, "last_bytes", 0)
            meta.bandwidth_mb += (got_bytes / (1024 * 1024)) if got_bytes else 0.25
            if not items:
                meta.requests_blocked += 1
                meta.transport_error = meta.transport_error or "bulk feed returned no rows"
            raise _BulkDone()

        urls = adapter.list_urls(client)[: settings.scraper_max_pages]
        for url in urls:
            res = fetch_url(client, url)
            meta.requests_total += 1
            meta.bandwidth_mb += res.mb_down
            if res.latency_ms:
                meta.latencies_ms.append(res.latency_ms)
            if res.attempts > 1:
                meta.requests_retried += 1

            if res.was_blocked or not res.ok:
                meta.requests_blocked += 1
                if sticky and not rotated_once:
                    # unrecoverable on this IP — mint one fresh sticky session
                    rotated_once = True
                    client.close()
                    sid = ProxyClient.new_session_id()
                    client = proxy.client(sid)
                    retry = fetch_url(client, url)
                    meta.requests_total += 1
                    meta.bandwidth_mb += retry.mb_down
                    if retry.latency_ms:
                        meta.latencies_ms.append(retry.latency_ms)
                    if not retry.ok:
                        meta.requests_blocked += 1
                        continue
                    res = retry
                else:
                    continue

            parsed = adapter.parse(res.html or "", url)
            if parsed is not None:
                items.append(parsed)
    except _BulkDone:
        pass  # bulk adapter already populated items + meta
    except Exception as e:  # transport-level or parser blowups must not kill the run
        meta.transport_error = f"{type(e).__name__}: {e}"
    finally:
        client.close()

    duration_ms = int((time.perf_counter() - t0) * 1000)
    return process_and_store(db, items, source=name, meta=meta,
                             duration_ms=duration_ms, deliver=deliver)


def crawl_all(db: Session, *, deliver=None) -> list[CrawlResult]:
    """Crawl every registered source. One failing source never stops the others."""
    results: list[CrawlResult] = []
    for name in REGISTRY:
        try:
            results.append(crawl_source(db, name, deliver=deliver))
        except ScraperDisabled:
            raise
        except Exception as e:
            results.append(CrawlResult(
                source=name, status="failed", records_found=0, new_records=0,
                duplicates=0, low_confidence=0, alerts_sent=0, duration_ms=0,
                error=f"{type(e).__name__}: {e}",
            ))
    return results