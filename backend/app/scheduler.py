"""Background scheduler — runs ``crawl_all`` on a fixed cadence.

Started from the FastAPI lifespan *only when* ``SCRAPER_ENABLED=true`` so dev
servers and CI never spawn crawlers. Each run opens its own DB session because it
executes outside the request lifecycle.
"""

from __future__ import annotations

import logging

from apscheduler.schedulers.background import BackgroundScheduler

from .config import settings
from .db import SessionLocal
from .run import crawl_all

log = logging.getLogger("watchtower.scheduler")

_scheduler: BackgroundScheduler | None = None


def _job() -> None:
    log.info("Scheduled crawl starting")
    with SessionLocal() as db:
        try:
            results = crawl_all(db)
            for r in results:
                log.info("  %s: %s new=%d found=%d alerts=%d",
                         r.source, r.status, r.new_records, r.records_found, r.alerts_sent)
        except Exception:
            log.exception("Scheduled crawl failed")


def start() -> None:
    global _scheduler
    if _scheduler is not None:
        return
    _scheduler = BackgroundScheduler(daemon=True)
    _scheduler.add_job(
        _job,
        "interval",
        minutes=max(1, settings.scraper_interval_min),
        id="crawl_all",
        max_instances=1,
        coalesce=True,
    )
    _scheduler.start()
    log.info("Scheduler started — crawling every %d min", settings.scraper_interval_min)


def shutdown() -> None:
    global _scheduler
    if _scheduler is not None:
        _scheduler.shutdown(wait=False)
        _scheduler = None
