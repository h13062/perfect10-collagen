"""Sprint 1 test checkpoint: login + protected-endpoint access control."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import jwt

from app.config import get_settings
from app.seed import ADMIN_ID


# --------------------------------------------------------------------------- #
# Login
# --------------------------------------------------------------------------- #
def test_login_with_correct_credentials_returns_token(client, settings):
    resp = client.post(
        "/api/auth/login",
        json={"email": settings.seed_admin_email, "password": settings.seed_admin_password},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["user"]["role"] == "admin"
    assert body["user"]["email"] == settings.seed_admin_email
    assert "password_hash" not in body["user"]


def test_login_with_wrong_password_is_rejected(client, settings):
    resp = client.post(
        "/api/auth/login",
        json={"email": settings.seed_admin_email, "password": "not-the-password"},
    )
    assert resp.status_code == 401


def test_login_with_unknown_email_is_rejected(client):
    resp = client.post(
        "/api/auth/login",
        json={"email": "ghost@nowhere.com", "password": "whatever123"},
    )
    assert resp.status_code == 401


def test_login_email_is_case_insensitive(client, settings):
    resp = client.post(
        "/api/auth/login",
        json={
            "email": settings.seed_admin_email.upper(),
            "password": settings.seed_admin_password,
        },
    )
    assert resp.status_code == 200


def test_login_missing_fields_returns_422(client):
    resp = client.post("/api/auth/login", json={"email": "a@b.com"})
    assert resp.status_code == 422


# --------------------------------------------------------------------------- #
# Protected endpoint: /api/auth/me
# --------------------------------------------------------------------------- #
def test_protected_endpoint_rejects_missing_token(client):
    assert client.get("/api/auth/me").status_code == 401


def test_protected_endpoint_rejects_malformed_token(client, auth_header):
    resp = client.get("/api/auth/me", headers=auth_header("this.is.not.a.jwt"))
    assert resp.status_code == 401


def test_protected_endpoint_rejects_expired_token(client, auth_header):
    s = get_settings()
    expired = jwt.encode(
        {
            "sub": ADMIN_ID,
            "role": "admin",
            "exp": datetime.now(timezone.utc) - timedelta(minutes=1),
        },
        s.jwt_secret,
        algorithm=s.jwt_algorithm,
    )
    assert client.get("/api/auth/me", headers=auth_header(expired)).status_code == 401


def test_protected_endpoint_rejects_token_signed_with_wrong_secret(client, auth_header):
    forged = jwt.encode(
        {"sub": ADMIN_ID, "role": "admin", "exp": datetime.now(timezone.utc) + timedelta(hours=1)},
        "attacker-secret-that-is-also-32-bytes-long",
        algorithm="HS256",
    )
    assert client.get("/api/auth/me", headers=auth_header(forged)).status_code == 401


def test_protected_endpoint_accepts_valid_token(client, admin_token, auth_header, settings):
    resp = client.get("/api/auth/me", headers=auth_header(admin_token))
    assert resp.status_code == 200
    assert resp.json()["email"] == settings.seed_admin_email


def test_token_for_deleted_user_is_rejected(client, admin_token, auth_header, db):
    db.profiles.delete(ADMIN_ID)
    resp = client.get("/api/auth/me", headers=auth_header(admin_token))
    assert resp.status_code == 401


# --------------------------------------------------------------------------- #
# Admin-only role guard: /api/profiles
# --------------------------------------------------------------------------- #
def test_admin_route_forbidden_for_rep(client, rep_token, auth_header):
    resp = client.get("/api/profiles", headers=auth_header(rep_token))
    assert resp.status_code == 403


def test_admin_route_allowed_for_admin(client, admin_token, auth_header):
    resp = client.get("/api/profiles", headers=auth_header(admin_token))
    assert resp.status_code == 200
    assert len(resp.json()) == 4  # 1 admin + 3 reps from seed


def test_reps_route_allowed_for_any_authenticated_user(client, rep_token, auth_header):
    resp = client.get("/api/profiles/reps", headers=auth_header(rep_token))
    assert resp.status_code == 200
    assert len(resp.json()) == 3
    assert all(p["role"] == "rep" for p in resp.json())


def test_reps_route_rejects_anonymous(client):
    assert client.get("/api/profiles/reps").status_code == 401
