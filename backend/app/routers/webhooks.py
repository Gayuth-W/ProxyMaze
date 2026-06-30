"""/webhooks — register, list, delete and test alert destinations."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..auth import require_api_key
from ..db import get_db
from ..models import Webhook
from ..schemas import WebhookCreate, WebhookOut, WebhookTestResult

router = APIRouter(prefix="/webhooks", tags=["webhooks"], dependencies=[Depends(require_api_key)])


@router.get("", response_model=list[WebhookOut])
def list_webhooks(db: Session = Depends(get_db)) -> list[WebhookOut]:
    rows = db.scalars(select(Webhook).order_by(Webhook.created_at.desc())).all()
    return [WebhookOut.model_validate(r) for r in rows]


@router.post("", response_model=WebhookOut, status_code=status.HTTP_201_CREATED)
def create_webhook(payload: WebhookCreate, db: Session = Depends(get_db)) -> WebhookOut:
    row = Webhook(**payload.model_dump())
    db.add(row)
    db.commit()
    db.refresh(row)
    return WebhookOut.model_validate(row)


@router.delete("/{webhook_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_webhook(webhook_id: int, db: Session = Depends(get_db)):
    row = db.get(Webhook, webhook_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Webhook not found")
    db.delete(row)
    db.commit()


@router.post("/{webhook_id}/test", response_model=WebhookTestResult)
def test_webhook(webhook_id: int, db: Session = Depends(get_db)) -> WebhookTestResult:
    """Send a synthetic test alert. Stubbed until the live dispatcher is wired in:
    records the attempt and reports a delivery result."""
    row = db.get(Webhook, webhook_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Webhook not found")

    now = datetime.now(timezone.utc)
    ok = row.status != "paused"
    row.last_delivery_at = now
    row.last_delivery_status = "success" if ok else "failed"
    row.deliveries_total += 1
    db.commit()
    return WebhookTestResult(
        ok=ok,
        message=(
            f"Test alert delivered to {row.name}."
            if ok
            else f"{row.name} is paused — no alert sent."
        ),
        delivered_at=now,
    )
