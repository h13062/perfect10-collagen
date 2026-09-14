"""Commission schedule, manual adjustments, and the commission report.

Reads (schedule + report) are open to any authenticated user. Editing the
schedule and managing adjustments are admin-only.
"""
from __future__ import annotations

from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, Query, Response, status

from app.deps import get_current_user, require_admin
from app.repositories.memory import MockDB, get_db
from app.schemas import (
    CommissionAdjustmentCreate,
    CommissionAdjustmentPublic,
    CommissionAdjustmentUpdate,
    CommissionReportResponse,
    CommissionScheduleUpdate,
    CommissionTier,
    ProfilePublic,
)
from app.services import analytics, commission_service

router = APIRouter(prefix="/commission", tags=["commission"])


# --- schedule -------------------------------------------------------------- #
@router.get("/tiers", response_model=list[CommissionTier])
def get_commission_tiers(
    db: MockDB = Depends(get_db),
    _user: ProfilePublic = Depends(get_current_user),
) -> list[dict]:
    """The shared marginal schedule, keyed on a rep's box volume for the month."""
    return commission_service.describe_schedule(db)


@router.put("/tiers", response_model=list[CommissionTier])
def replace_commission_tiers(
    payload: CommissionScheduleUpdate,
    db: MockDB = Depends(get_db),
    _admin: ProfilePublic = Depends(require_admin),
) -> list[dict]:
    """Replace the whole schedule (admin). Validated atomically."""
    return commission_service.replace_schedule(db, payload)


@router.post("/tiers/reset", response_model=list[CommissionTier])
def reset_commission_tiers(
    db: MockDB = Depends(get_db),
    _admin: ProfilePublic = Depends(require_admin),
) -> list[dict]:
    """Restore the built-in default schedule (admin)."""
    return commission_service.reset_schedule(db)


# --- manual adjustments --------------------------------------------------- #
@router.get("/adjustments", response_model=list[CommissionAdjustmentPublic])
def list_commission_adjustments(
    db: MockDB = Depends(get_db),
    _admin: ProfilePublic = Depends(require_admin),
    rep_id: Optional[str] = Query(default=None),
    date_from: Optional[date] = Query(default=None),
    date_to: Optional[date] = Query(default=None),
) -> list[dict]:
    rows = commission_service.list_adjustments(
        db, rep_id=rep_id, date_from=date_from, date_to=date_to
    )
    return [commission_service.to_public(db, r) for r in rows]


@router.post(
    "/adjustments",
    response_model=CommissionAdjustmentPublic,
    status_code=status.HTTP_201_CREATED,
)
def create_commission_adjustment(
    payload: CommissionAdjustmentCreate,
    db: MockDB = Depends(get_db),
    admin: ProfilePublic = Depends(require_admin),
) -> dict:
    row = commission_service.create_adjustment(db, payload, admin)
    return commission_service.to_public(db, row)


@router.patch("/adjustments/{adjustment_id}", response_model=CommissionAdjustmentPublic)
def update_commission_adjustment(
    adjustment_id: str,
    payload: CommissionAdjustmentUpdate,
    db: MockDB = Depends(get_db),
    _admin: ProfilePublic = Depends(require_admin),
) -> dict:
    row = commission_service.update_adjustment(db, adjustment_id, payload)
    return commission_service.to_public(db, row)


@router.delete("/adjustments/{adjustment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_commission_adjustment(
    adjustment_id: str,
    db: MockDB = Depends(get_db),
    _admin: ProfilePublic = Depends(require_admin),
) -> Response:
    commission_service.delete_adjustment(db, adjustment_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# --- report ------------------------------------------------------------- #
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
