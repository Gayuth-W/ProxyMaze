"""Liveness / status endpoint — intentionally unauthenticated."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter

from .. import __version__

router = APIRouter(tags=["system"])


@router.get("/health")
def health() -> dict:
    return {
        "status": "ok",
        "service": "watchtower-api",
        "version": __version__,
        "time": datetime.now(timezone.utc).isoformat(),
    }
