"""Team / profile business rules (admin-managed)."""
from __future__ import annotations

import io
import logging
from typing import Optional

import qrcode
import qrcode.image.svg

from app.repositories.base import Record
from app.repositories.memory import MockDB
from app.schemas import ProfileCreate, ProfilePublic, ProfileUpdate
from app.security import hash_password
from app.services.errors import ConflictError, NotFoundError, ValidationError

logger = logging.getLogger(__name__)


def _active_admins(db: MockDB) -> list[Record]:
    return [
        p for p in db.profiles.list() if p["role"] == "admin" and p.get("is_active", True)
    ]


def list_profiles(
    db: MockDB,
    *,
    role: Optional[str] = None,
    include_inactive: bool = False,
) -> list[Record]:
    rows = db.profiles.list()
    if role:
        rows = [r for r in rows if r["role"] == role]
    if not include_inactive:
        rows = [r for r in rows if r.get("is_active", True)]
    return sorted(rows, key=lambda r: (r["role"] != "admin", r["name"].lower()))


def list_active_reps(db: MockDB) -> list[Record]:
    return sorted(
        (r for r in db.profiles.list() if r["role"] == "rep" and r.get("is_active", True)),
        key=lambda r: r["name"].lower(),
    )


def get_profile(db: MockDB, profile_id: str) -> Record:
    row = db.profiles.get(profile_id)
    if row is None:
        raise NotFoundError(f"Profile {profile_id} not found")
    return row


def create_profile(db: MockDB, payload: ProfileCreate) -> Record:
    if db.profiles.find_by_email(payload.email) is not None:
        raise ConflictError(f"Email {payload.email!r} is already in use")
    data = payload.model_dump(exclude={"password"})
    data["is_active"] = True
    data["password_hash"] = hash_password(payload.password)
    created = db.profiles.create(data)
    logger.info("Created profile %s (%s, %s)", created["id"], created["email"], created["role"])
    return created


def update_profile(
    db: MockDB, profile_id: str, payload: ProfileUpdate, acting_user: ProfilePublic
) -> Record:
    existing = db.profiles.get(profile_id)
    if existing is None:
        raise NotFoundError(f"Profile {profile_id} not found")

    changes = payload.model_dump(exclude_unset=True)

    if "email" in changes:
        other = db.profiles.find_by_email(changes["email"])
        if other is not None and other["id"] != profile_id:
            raise ConflictError(f"Email {changes['email']!r} is already in use")

    if "password" in changes:
        pw = changes.pop("password")
        if pw:
            changes["password_hash"] = hash_password(pw)

    _guard_admin_and_self(existing, changes, acting_user, db)

    updated = db.profiles.update(profile_id, changes)
    logger.info("Updated profile %s: %s", profile_id, sorted(changes))
    return updated


def deactivate_profile(db: MockDB, profile_id: str, acting_user: ProfilePublic) -> None:
    existing = db.profiles.get(profile_id)
    if existing is None:
        raise NotFoundError(f"Profile {profile_id} not found")
    _guard_admin_and_self(existing, {"is_active": False}, acting_user, db)
    db.profiles.update(profile_id, {"is_active": False})
    logger.info("Deactivated profile %s", profile_id)


def qr_svg(db: MockDB, profile_id: str, base_url: str) -> bytes:
    """An SVG QR code encoding ``{base_url}/r/{profile_id}`` - scanning it opens
    the Log-a-sale form with this profile pre-filled as the rep (see
    ``app/routers/dev.py``'s sibling, the ``/r/:repId`` deep link on the frontend).
    """
    profile = db.profiles.get(profile_id)
    if profile is None:
        raise NotFoundError(f"Profile {profile_id} not found")

    url = f"{base_url.rstrip('/')}/r/{profile_id}"
    image = qrcode.make(url, image_factory=qrcode.image.svg.SvgPathImage)
    buffer = io.BytesIO()
    image.save(buffer)
    return buffer.getvalue()


def _guard_admin_and_self(
    existing: Record, changes: Record, acting_user: ProfilePublic, db: MockDB
) -> None:
    deactivating = changes.get("is_active") is False
    demoting = changes.get("role") == "rep" and existing["role"] == "admin"

    if deactivating and existing["id"] == acting_user.id:
        raise ValidationError("You cannot deactivate your own account")

    removes_an_admin = existing["role"] == "admin" and existing.get("is_active", True) and (
        deactivating or demoting
    )
    if removes_an_admin and len(_active_admins(db)) <= 1:
        raise ValidationError("Cannot remove the last active admin")
