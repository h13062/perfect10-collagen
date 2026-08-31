"""Commission schedule + commission report."""
from __future__ import annotations

from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, Query

from app.deps import get_current_user
from app.repositories.memory import MockDB, get_db
from app.schemas import CommissionReportResponse, CommissionTier, ProfilePublic
from app.services import analytics
from app.services.commission import describe_tiers

router = APIRouter(prefix="/commission", tags=["commission"])


# Static paths only here - no ordering hazard, but keep the schedule first.
@router.get("/tiers", response_model=list[CommissionTier])
def get_commission_tiers(_user: ProfilePublic = Depends(get_current_user)) -> list[dict]:
    """The shared marginal schedule, keyed on a rep's box volume for the month."""
    return describe_tiers()


@router.get("/report", response_model=CommissionReportResponse)
def get_commission_report(
    db: MockDB = Depends(get_db),
    _user: ProfilePublic = Depends(get_current_user),
    date_from: Optional[date] = Query(default=None),
    date_to: Optional[date] = Query(default=None),
    rep_id: Optional[str] = Query(default=None),
) -> dict:
    """Commission earned per rep over a period (default: current calendar month)."""
    return analytics.commission_report(db, date_from, date_to, rep_id)
