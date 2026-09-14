"""Team / profile endpoints.

Read is available to any authenticated user (rep dropdowns); create / update /
deactivate are admin-only. Static routes (``/reps``, ``/me/qr.svg``) are
declared before ``/{profile_id}`` and ``/{profile_id}/qr.svg`` - otherwise the
dynamic route would swallow them (see docs/bug-log.md).
"""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query, Response, status

from app.config import get_settings
from app.deps import get_current_user, require_admin
from app.repositories.memory import MockDB, get_db
from app.schemas import ProfileCreate, ProfilePublic, ProfileUpdate
from app.services import profile_service

router = APIRouter(prefix="/profiles", tags=["profiles"])

_QR_HEADERS = {"Cache-Control": "public, max-age=86400"}


@router.get("/reps", response_model=list[ProfilePublic])
def list_reps(
    _user: ProfilePublic = Depends(get_current_user),
    db: MockDB = Depends(get_db),
) -> list[dict]:
    """Active sales reps - available to any authenticated user (for dropdowns)."""
    return profile_service.list_active_reps(db)


@router.get("/me/qr.svg")
def get_my_qr(
    user: ProfilePublic = Depends(get_current_user),
    db: MockDB = Depends(get_db),
) -> Response:
    """The caller's own QR code - any authenticated user."""
    svg = profile_service.qr_svg(db, user.id, get_settings().public_base_url)
    return Response(content=svg, media_type="image/svg+xml", headers=_QR_HEADERS)


@router.get("", response_model=list[ProfilePublic])
def list_profiles(
    _admin: ProfilePublic = Depends(require_admin),
    db: MockDB = Depends(get_db),
    role: Optional[str] = Query(default=None, pattern="^(admin|rep)$"),
    include_inactive: bool = Query(default=False),
) -> list[dict]:
    """Full team roster - admin only."""
    return profile_service.list_profiles(db, role=role, include_inactive=include_inactive)


@router.post("", response_model=ProfilePublic, status_code=status.HTTP_201_CREATED)
def create_profile(
    payload: ProfileCreate,
    _admin: ProfilePublic = Depends(require_admin),
    db: MockDB = Depends(get_db),
) -> dict:
    return profile_service.create_profile(db, payload)


@router.get("/{profile_id}", response_model=ProfilePublic)
def get_profile(
    profile_id: str,
    _admin: ProfilePublic = Depends(require_admin),
    db: MockDB = Depends(get_db),
) -> dict:
    return profile_service.get_profile(db, profile_id)


@router.patch("/{profile_id}", response_model=ProfilePublic)
def update_profile(
    profile_id: str,
    payload: ProfileUpdate,
    admin: ProfilePublic = Depends(require_admin),
    db: MockDB = Depends(get_db),
) -> dict:
    return profile_service.update_profile(db, profile_id, payload, admin)


@router.delete("/{profile_id}", status_code=status.HTTP_204_NO_CONTENT)
def deactivate_profile(
    profile_id: str,
    admin: ProfilePublic = Depends(require_admin),
    db: MockDB = Depends(get_db),
) -> Response:
    profile_service.deactivate_profile(db, profile_id, admin)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{profile_id}/qr.svg")
def get_profile_qr(
    profile_id: str,
    _admin: ProfilePublic = Depends(require_admin),
    db: MockDB = Depends(get_db),
) -> Response:
    """Any profile's QR code - admin only. 404 if the profile doesn't exist."""
    svg = profile_service.qr_svg(db, profile_id, get_settings().public_base_url)
    return Response(content=svg, media_type="image/svg+xml", headers=_QR_HEADERS)
