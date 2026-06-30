"""/watchlists — full CRUD."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..auth import require_api_key
from ..db import get_db
from ..models import Watchlist
from ..schemas import WatchlistCreate, WatchlistOut, WatchlistUpdate

router = APIRouter(prefix="/watchlists", tags=["watchlists"], dependencies=[Depends(require_api_key)])


@router.get("", response_model=list[WatchlistOut])
def list_watchlists(db: Session = Depends(get_db)) -> list[WatchlistOut]:
    rows = db.scalars(select(Watchlist).order_by(Watchlist.created_at.desc())).all()
    return [WatchlistOut.model_validate(r) for r in rows]


@router.post("", response_model=WatchlistOut, status_code=status.HTTP_201_CREATED)
def create_watchlist(payload: WatchlistCreate, db: Session = Depends(get_db)) -> WatchlistOut:
    row = Watchlist(**payload.model_dump())
    db.add(row)
    db.commit()
    db.refresh(row)
    return WatchlistOut.model_validate(row)


@router.get("/{watchlist_id}", response_model=WatchlistOut)
def get_watchlist(watchlist_id: int, db: Session = Depends(get_db)) -> WatchlistOut:
    row = db.get(Watchlist, watchlist_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Watchlist not found")
    return WatchlistOut.model_validate(row)


@router.patch("/{watchlist_id}", response_model=WatchlistOut)
def update_watchlist(
    watchlist_id: int, payload: WatchlistUpdate, db: Session = Depends(get_db)
) -> WatchlistOut:
    row = db.get(Watchlist, watchlist_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Watchlist not found")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(row, key, value)
    db.commit()
    db.refresh(row)
    return WatchlistOut.model_validate(row)


@router.delete("/{watchlist_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_watchlist(watchlist_id: int, db: Session = Depends(get_db)):
    row = db.get(Watchlist, watchlist_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Watchlist not found")
    db.delete(row)
    db.commit()
