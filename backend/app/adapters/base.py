# adapters/base.py
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime
from typing import Protocol
import httpx


@dataclass
class RawItem:
    source: str
    source_url: str
    title: str
    body: str = ""
    cve: str | None = None
    published_at: datetime | None = None
    extra: dict = field(default_factory=dict)


class Adapter(Protocol):
    name: str
    base_url: str
    proxy_mode: str
    def list_urls(self, client: httpx.Client) -> list[str]: ...
    def parse(self, html: str, url: str) -> RawItem | None: ...