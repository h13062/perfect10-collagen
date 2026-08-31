"""Team / profile endpoints.

Sprint 1 scope: read-only listing, used to exercise the auth + admin guard.
Full profile CRUD ("add a rep") lands in a later sprint.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends

from app.deps import get_current_user, require_admin
from app.repositories.memory import MockDB, get_db
from app.schemas import ProfilePublic

router = APIRouter(prefix="/profiles", tags=["profiles"])


@router.get("/reps", response_model=list[ProfilePublic])
def list_reps(
    _user: ProfilePublic = Depends(get_current_user),
    db: MockDB = Depends(get_db),
) -> list[dict]:
    """Every sales rep - available to any authenticated user (for dropdowns)."""
    return [p for p in db.profiles.list() if p.get("role") == "rep"]


@router.get("", response_model=list[ProfilePublic])
def list_profiles(
    _admin: ProfilePublic = Depends(require_admin),
    db: MockDB = Depends(get_db),
) -> list[dict]:
    """Full team roster - admin only."""
    return db.profiles.list()
