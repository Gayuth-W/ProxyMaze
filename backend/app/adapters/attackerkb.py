"""AttackerKB adapter — session-less source, per-request residential rotation.

⚠️ SELECTORS NEED LIVE TUNING (see the note in exploitdb.py). AttackerKB renders
a lot client-side; if the server-rendered HTML is too thin, it also exposes a
JSON API at /api/v1/topics — fetch that through the same rotating proxy and map
the fields into RawItem (same contract, no pipeline changes). HTML path below.
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from urllib.parse import urljoin

import httpx
from lxml import html as lxml_html

from ..scraper.fetch import fetch_url
from .base import RawItem

_TOPIC = re.compile(r"/topics/([A-Za-z0-9\-]+)")


class AttackerKBAdapter:
    name = "AttackerKB"
    base_url = "https://attackerkb.com"
    proxy_mode = "per-request rotation"

    listing_paths = ["/", "/topics?sort=newest"]

    def list_urls(self, client: httpx.Client) -> list[str]:
        urls: list[str] = []
        seen: set[str] = set()
        for path in self.listing_paths:
            res = fetch_url(client, urljoin(self.base_url, path))
            if not res.ok or not res.html:
                continue
            doc = lxml_html.fromstring(res.html)
            for href in doc.xpath('//a[contains(@href, "/topics/")]/@href'):
                m = _TOPIC.search(href)
                if not m:
                    continue
                full = urljoin(self.base_url, f"/topics/{m.group(1)}")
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
        body = first_text(['//div[contains(@class,"topic")]', '//main', '//article', '//body'])

        cve = None
        m = re.search(r"CVE-\d{4}-\d{4,7}", html)
        if m:
            cve = m.group(0)
        # AttackerKB topics are very often named after the CVE itself.
        if not cve:
            m2 = re.search(r"CVE-\d{4}-\d{4,7}", title)
            if m2:
                cve = m2.group(0)

        return RawItem(
            source=self.name, source_url=url, title=title, body=body, cve=cve,
            published_at=datetime.now(timezone.utc),
        )
