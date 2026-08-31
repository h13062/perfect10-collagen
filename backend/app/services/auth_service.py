"""Authentication rules: verify credentials, issue tokens."""
from __future__ import annotations

import logging

from app.repositories.memory import MockDB
from app.schemas import ProfilePublic, TokenResponse
from app.security import create_access_token, verify_password

logger = logging.getLogger(__name__)


class AuthError(Exception):
    """Raised on any failed login; the router maps this to HTTP 401."""


def authenticate(db: MockDB, email: str, password: str) -> dict:
    record = db.profiles.find_by_email(email)
    if record is None:
        logger.info("Login failed: no profile for %s", email)
        raise AuthError("Invalid email or password")
    if not verify_password(password, record.get("password_hash", "")):
        logger.info("Login failed: bad password for %s", email)
        raise AuthError("Invalid email or password")
    if not record.get("is_active", True):
        logger.info("Login failed: %s is deactivated", email)
        raise AuthError("This account has been deactivated")
    return record


def login(db: MockDB, email: str, password: str) -> TokenResponse:
    record = authenticate(db, email, password)
    token = create_access_token(subject=record["id"], role=record["role"])
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        user=ProfilePublic.model_validate(record),
    )
