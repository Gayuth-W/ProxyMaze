"""API-key authentication via the `X-API-Key` header.

Read endpoints could be left open for the demo, but the contract calls for a
single, simple header-based key check, so we apply it as a router dependency.
Requests without (or with a wrong) key are rejected with 401.
"""

from __future__ import annotations

from fastapi import Header, HTTPException, status

from .config import settings


async def require_api_key(x_api_key: str | None = Header(default=None)) -> None:
    if x_api_key != settings.api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid API key. Send it in the 'X-API-Key' header.",
        )
