"""Dashboard aggregation endpoint."""
from __future__ import annotations

from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, Query

from app.deps import get_current_user
from app.repositories.memory import MockDB, get_db
from app.schemas import DashboardResponse, ProfilePublic
from app.services import analytics

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("", response_model=DashboardResponse)
def get_dashboard(
    db: MockDB = Depends(get_db),
    _user: ProfilePublic = Depends(get_current_user),
    date_from: Optional[date] = Query(default=None),
    date_to: Optional[date] = Query(default=None),
) -> dict:
    """Team-wide totals, a daily revenue series, and a rep leaderboard.

    Defaults to the current calendar month when no dates are given.
    """
    return analytics.build_dashboard(db, date_from, date_to)
