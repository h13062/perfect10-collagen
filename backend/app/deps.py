"""Shared FastAPI dependencies: DB access and the auth chain."""
from __future__ import annotations

import logging

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.repositories.memory import MockDB, get_db
from app.schemas import ProfilePublic
from app.security import decode_access_token

logger = logging.getLogger(__name__)

_bearer = HTTPBearer(auto_error=False)

_CREDENTIALS_EXC = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Not authenticated",
    headers={"WWW-Authenticate": "Bearer"},
)


def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: MockDB = Depends(get_db),
) -> ProfilePublic:
    if creds is None or not creds.credentials:
        raise _CREDENTIALS_EXC
    try:
        payload = decode_access_token(creds.credentials)
    except jwt.PyJWTError as exc:
        logger.info("Rejected token: %s", exc)
        raise _CREDENTIALS_EXC from exc

    user_id = payload.get("sub")
    if not user_id:
        raise _CREDENTIALS_EXC

    record = db.profiles.get(user_id)
    if record is None:
        logger.info("Token subject %s no longer exists", user_id)
        raise _CREDENTIALS_EXC
    if not record.get("is_active", True):
        logger.info("Token subject %s is deactivated", user_id)
        raise _CREDENTIALS_EXC

    return ProfilePublic.model_validate(record)


def require_admin(user: ProfilePublic = Depends(get_current_user)) -> ProfilePublic:
    if user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin role required",
        )
    return user
