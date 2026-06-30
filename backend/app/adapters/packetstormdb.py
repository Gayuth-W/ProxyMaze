"""PacketStorm adapter — sticky residential session (T&C session gate).

The riskiest source (flagged in the proposal). PacketStorm presents a T&C/session
gate, so this adapter must run on a *single held IP* for the whole crawl — that is
why the registry marks it ``sticky session`` and ``run.crawl_source`` keeps one
session id across all requests, minting a fresh one only if the IP becomes
unrecoverable.

We *maintain* the session (sticky) rather than evading the gate: same cookie jar,
same IP, polite delays. If the gate sets a consent cookie via a normal link, the
client (cookies enabled, redirects followed) carries it for subsequent requests.

⚠️ SELECTORS NEED LIVE TUNING (see exploitdb.py). Confirm the consent-link href
and the file-listing/detail structure against a real page fetched through your
sticky proxy.
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from urllib.parse import urljoin

import httpx
from lxml import html as lxml_html

from ..scraper.fetch import fetch_url
from .base import RawItem

_FILE = re.compile(r"/files/(\d+)")


class PacketStormAdapter:
    name = "PacketStorm"
    base_url = "https://packetstormsecurity.com"
    proxy_mode = "sticky session"

    listing_paths = ["/files/", "/files/tags/exploit/"]

    def list_urls(self, client: httpx.Client) -> list[str]:
        # Touch the homepage first so any consent cookie is set on this sticky IP
        # before we walk the listings.
        fetch_url(client, self.base_url)

        urls: list[str] = []
        seen: set[str] = set()
        for path in self.listing_paths:
            res = fetch_url(client, urljoin(self.base_url, path))
            if not res.ok or not res.html:
                continue
            doc = lxml_html.fromstring(res.html)
            for href in doc.xpath('//a[contains(@href, "/files/")]/@href'):
                m = _FILE.search(href)
                if not m:
                    continue
                full = urljoin(self.base_url, f"/files/{m.group(1)}/")
                if full not in seen:
                    seen.add(full)
                    urls.append(full)
        return urls

    def parse(self, html: str, url: str) -> RawItem | None:
        doc = lxml_html.fromstring(html)

        def first_text(xpaths: list[str]) -> str:
            for xp in xpaths:
                vals = doc.xpath(xp)
                if vals:
                    t = vals[0]
                    t = t.text_content() if hasattr(t, "text_content") else str(t)
                    t = " ".join(t.split())
                    if t:
                        return t
            return ""

        title = first_text(['//h1', '//meta[@property="og:title"]/@content', '//title'])
        if not title:
            return None
        body = first_text(['//div[@id="news"]', '//div[contains(@class,"detail")]',
                           '//main', '//article', '//body'])

        cve = None
        m = re.search(r"CVE-\d{4}-\d{4,7}", html)
        if m:
            cve = m.group(0)

        return RawItem(
            source=self.name, source_url=url, title=title, body=body, cve=cve,
            published_at=datetime.now(timezone.utc),
        )
