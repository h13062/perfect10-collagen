"""Auth endpoints: login + current-user."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from app.deps import get_current_user
from app.repositories.memory import MockDB, get_db
from app.schemas import LoginRequest, ProfilePublic, TokenResponse
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: MockDB = Depends(get_db)) -> TokenResponse:
    try:
        return auth_service.login(db, payload.email, payload.password)
    except auth_service.AuthError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc


@router.get("/me", response_model=ProfilePublic)
def read_me(user: ProfilePublic = Depends(get_current_user)) -> ProfilePublic:
    return user
