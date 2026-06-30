"""Single proxied-GET primitive shared by every adapter.

Responsibilities:
* GET through the supplied httpx client (already routed via the proxy).
* Retry on 403 / 429 / 5xx / timeouts with exponential backoff + jitter.
* Report enough metadata (latency, blocked?, retries) for the crawl log and the
  proxy-health snapshot.
* Stay polite: honour a minimum inter-request delay.

The retries here reuse the *same* client (so a sticky session keeps its IP). The
decision to mint a brand-new sticky session after retries are exhausted lives one
level up, in ``run.crawl_source`` — exactly the proposal's "new sticky session only
if the existing IP becomes unrecoverable".
"""

from __future__ import annotations

import time
from dataclasses import dataclass

import httpx
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential_jitter,
)

from ..config import settings

# Statuses that mean "blocked / try again" rather than "this page is genuinely gone".
RETRYABLE_STATUSES = {403, 408, 425, 429, 500, 502, 503, 504}


class _Retryable(Exception):
    """Internal signal that an attempt failed in a way worth retrying."""

    def __init__(self, status: int | None, latency_ms: int):
        super().__init__(f"retryable status={status}")
        self.status = status
        self.latency_ms = latency_ms


@dataclass
class FetchResult:
    url: str
    ok: bool
    status_code: int | None
    html: str | None
    latency_ms: int
    attempts: int
    was_blocked: bool          # last/again a 403/429-style response
    bytes_down: int
    error: str | None = None

    @property
    def mb_down(self) -> float:
        return round(self.bytes_down / (1024 * 1024), 4)


def fetch_url(client: httpx.Client, url: str, *, polite: bool = True) -> FetchResult:
    """Fetch one URL with retries. Never raises — always returns a FetchResult."""
    if polite and settings.scraper_min_delay_ms > 0:
        time.sleep(settings.scraper_min_delay_ms / 1000.0)

    attempts = {"n": 0}

    @retry(
        reraise=True,
        stop=stop_after_attempt(max(1, settings.scraper_max_retries)),
        wait=wait_exponential_jitter(initial=0.8, max=8.0),
        retry=retry_if_exception_type(_Retryable),
    )
    def _get() -> httpx.Response:
        attempts["n"] += 1
        t0 = time.perf_counter()
        resp = client.get(url)
        latency = int((time.perf_counter() - t0) * 1000)
        if resp.status_code in RETRYABLE_STATUSES:
            raise _Retryable(resp.status_code, latency)
        resp._wt_latency_ms = latency  # type: ignore[attr-defined]
        return resp

    try:
        resp = _get()
        latency = getattr(resp, "_wt_latency_ms", 0)
        body = resp.content or b""
        ok = 200 <= resp.status_code < 300 and bool(body)
        return FetchResult(
            url=url,
            ok=ok,
            status_code=resp.status_code,
            html=resp.text if ok else None,
            latency_ms=latency,
            attempts=attempts["n"],
            was_blocked=False,
            bytes_down=len(body),
            error=None if ok else f"HTTP {resp.status_code}",
        )
    except _Retryable as r:
        # Exhausted retries against a blocking status — caller may rotate session.
        return FetchResult(
            url=url, ok=False, status_code=r.status, html=None,
            latency_ms=r.latency_ms, attempts=attempts["n"], was_blocked=True,
            bytes_down=0, error=f"blocked after {attempts['n']} attempts (HTTP {r.status})",
        )
    except (httpx.TimeoutException, httpx.TransportError) as e:
        return FetchResult(
            url=url, ok=False, status_code=None, html=None, latency_ms=0,
            attempts=attempts["n"], was_blocked=True, bytes_down=0,
            error=f"{type(e).__name__}: {e}",
        )
    except httpx.HTTPError as e:
        return FetchResult(
            url=url, ok=False, status_code=None, html=None, latency_ms=0,
            attempts=attempts["n"], was_blocked=False, bytes_down=0,
            error=f"{type(e).__name__}: {e}",
        )


def probe_exit_ip(client: httpx.Client) -> str | None:
    """Best-effort: ask ipinfo for the current exit IP (costs one small request).

    Used by scripts/check_proxy.py and, when SCRAPER_PROBE_IP=true, once per crawl
    so the crawl log can show a (masked) real residential IP.
    """
    try:
        r = client.get("https://ipinfo.io/json", timeout=10.0)
        if r.status_code == 200:
            return r.json().get("ip")
    except httpx.HTTPError:
        pass
    return None
