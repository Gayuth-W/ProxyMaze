"""Torch Labs residential proxy client (proxiess.com gateway format).

This provider encodes ALL steering flags in the PASSWORD, not the username:

    rotating:  user=Mng4bNsb  pass=BASE-country-us_streaming-1
    sticky:    user=Mng4bNsb  pass=BASE-country-us_session-<sid>_lifetime-1h_streaming-1

So the username is always the plain sub-user. Rotating uses the password as-is
(new IP per request). Sticky swaps in a fresh session id via a password *template*
you paste straight from the dashboard's sticky string (replace the session id with
{sid}). On an unrecoverable failure the caller mints a new sid (see run.crawl_source).
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass

import httpx

from ..config import settings


@dataclass(frozen=True)
class ProxyConfig:
    host: str
    port: int
    username: str
    password: str                     # full ROTATING password incl. flags
    sticky_password_template: str     # STICKY password with {sid} placeholder

    @classmethod
    def from_settings(cls) -> "ProxyConfig":
        return cls(
            host=settings.torch_proxy_host,
            port=settings.torch_proxy_port,
            username=settings.torch_proxy_username,
            password=settings.torch_proxy_password,
            sticky_password_template=(
                settings.torch_sticky_password_template or settings.torch_proxy_password
            ),
        )

    @property
    def configured(self) -> bool:
        return bool(self.host and self.port and self.username and self.password)


class ProxyClient:
    """Builds proxy URLs / httpx clients for rotating or sticky residential access."""

    def __init__(self, cfg: ProxyConfig | None = None) -> None:
        self.cfg = cfg or ProxyConfig.from_settings()
        if not self.cfg.configured:
            raise RuntimeError(
                "Torch proxy is not configured. Set TORCH_PROXY_HOST/PORT/USERNAME/"
                "PASSWORD in .env (paste them from the dashboard's Generate screen)."
            )

    def _credentials(self, sid: str | None) -> tuple[str, str]:
        if sid is None:
            return self.cfg.username, self.cfg.password
        return self.cfg.username, self.cfg.sticky_password_template.format(sid=sid)

    def proxy_url(self, sid: str | None = None) -> str:
        """``http://<user>:<pass>@<host>:<port>`` — sid=None rotates, sid sticks."""
        user, pwd = self._credentials(sid)
        return f"http://{user}:{pwd}@{self.cfg.host}:{self.cfg.port}"

    def client(self, sid: str | None = None, *, timeout: float | None = None) -> httpx.Client:
        return httpx.Client(
            proxy=self.proxy_url(sid),
            timeout=timeout if timeout is not None else settings.scraper_timeout_s,
            follow_redirects=True,
            headers=DEFAULT_HEADERS,
        )

    @staticmethod
    def new_session_id() -> str:
        return uuid.uuid4().hex[:8]


DEFAULT_HEADERS: dict[str, str] = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection": "keep-alive",
    "Upgrade-Insecure-Requests": "1",
}


def mask_ip(ip: str | None) -> str | None:
    if not ip:
        return None
    parts = ip.strip().split(".")
    return ".".join(parts[:3] + ["x"]) if len(parts) == 4 else ip
