"""Watch Tower API — FastAPI application entrypoint."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import __version__
from .config import settings
from .db import Base, SessionLocal, engine
from .routers import (
    findings,
    health,
    overview,
    proxy_health,
    sources,
    watchlists,
    webhooks,
)
from .seed import seed


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    if settings.seed_on_startup:
        with SessionLocal() as db:
            seed(db)
    yield


app = FastAPI(
    title="Watch Tower API",
    version=__version__,
    description=(
        "Automated threat-intelligence pipeline — monitors Exploit-DB, AttackerKB and "
        "PacketStorm, normalises findings, and serves them to the analyst dashboard, "
        "SIEM consumers and alert webhooks."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(overview.router)
app.include_router(findings.router)
app.include_router(sources.router)
app.include_router(proxy_health.router)
app.include_router(watchlists.router)
app.include_router(webhooks.router)


@app.get("/", tags=["system"])
def root() -> dict:
    return {
        "name": "Watch Tower API",
        "version": __version__,
        "docs": "/docs",
        "health": "/health",
    }
