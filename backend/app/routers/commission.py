"""Commission schedule endpoint. The commission *report* lands in Sprint 4."""
from __future__ import annotations

from fastapi import APIRouter, Depends

from app.deps import get_current_user
from app.schemas import CommissionTier, ProfilePublic
from app.services.commission import describe_tiers

router = APIRouter(prefix="/commission", tags=["commission"])


@router.get("/tiers", response_model=list[CommissionTier])
def get_commission_tiers(_user: ProfilePublic = Depends(get_current_user)) -> list[dict]:
    """The shared marginal schedule, keyed on a rep's box volume for the month."""
    return describe_tiers()
