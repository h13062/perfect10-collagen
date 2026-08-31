"""Sprint 5: full profile (team) CRUD + deactivation guards."""
from __future__ import annotations

import pytest

from app.seed import ADMIN_ID, REP_DANA


@pytest.fixture
def admin_h(admin_token, auth_header):
    return auth_header(admin_token)


@pytest.fixture
def rep_h(rep_token, auth_header):
    return auth_header(rep_token)


def _new_rep(client, admin_h, **over):
    body = {"name": "New Rep", "email": "newrep@collagencrm.com", "password": "newrep123", "role": "rep"}
    body.update(over)
    return client.post("/api/profiles", headers=admin_h, json=body)


# --------------------------------------------------------------------------- #
# Access control
# --------------------------------------------------------------------------- #
def test_list_is_admin_only(client, rep_h):
    assert client.get("/api/profiles").status_code == 401
    assert client.get("/api/profiles", headers=rep_h).status_code == 403


def test_create_update_delete_are_admin_only(client, rep_h):
    assert _new_rep(client, rep_h).status_code == 403
    assert client.patch(f"/api/profiles/{REP_DANA}", headers=rep_h, json={"name": "X"}).status_code == 403
    assert client.delete(f"/api/profiles/{REP_DANA}", headers=rep_h).status_code == 403


# --------------------------------------------------------------------------- #
# Create
# --------------------------------------------------------------------------- #
def test_create_rep_then_they_can_log_in(client, admin_h):
    resp = _new_rep(client, admin_h)
    assert resp.status_code == 201
    body = resp.json()
    assert body["is_active"] is True
    assert body["role"] == "rep"
    assert "password" not in body and "password_hash" not in body

    login = client.post(
        "/api/auth/login", json={"email": "newrep@collagencrm.com", "password": "newrep123"}
    )
    assert login.status_code == 200


def test_create_duplicate_email_is_conflict(client, admin_h):
    assert _new_rep(client, admin_h, email="dana@collagencrm.com").status_code == 409


def test_create_short_password_is_422(client, admin_h):
    assert _new_rep(client, admin_h, password="123").status_code == 422


# --------------------------------------------------------------------------- #
# List / filter
# --------------------------------------------------------------------------- #
def test_list_filters_by_role_and_active(client, admin_h):
    _new_rep(client, admin_h, email="temp@collagencrm.com")
    all_active = client.get("/api/profiles", headers=admin_h).json()
    assert len(all_active) == 5  # 1 admin + 3 seeded reps + 1 new

    reps_only = client.get("/api/profiles", headers=admin_h, params={"role": "rep"}).json()
    assert all(p["role"] == "rep" for p in reps_only)

    created = _new_rep(client, admin_h, email="gone@collagencrm.com").json()
    client.delete(f"/api/profiles/{created['id']}", headers=admin_h)
    assert created["id"] not in {p["id"] for p in client.get("/api/profiles", headers=admin_h).json()}
    with_inactive = client.get(
        "/api/profiles", headers=admin_h, params={"include_inactive": True}
    ).json()
    assert created["id"] in {p["id"] for p in with_inactive}


def test_reps_dropdown_excludes_deactivated(client, admin_h, rep_h):
    created = _new_rep(client, admin_h, email="soon@collagencrm.com").json()
    assert created["id"] in {r["id"] for r in client.get("/api/profiles/reps", headers=rep_h).json()}
    client.delete(f"/api/profiles/{created['id']}", headers=admin_h)
    assert created["id"] not in {r["id"] for r in client.get("/api/profiles/reps", headers=rep_h).json()}


# --------------------------------------------------------------------------- #
# Update
# --------------------------------------------------------------------------- #
def test_update_name_and_email_persist(client, admin_h):
    rep = _new_rep(client, admin_h).json()
    resp = client.patch(
        f"/api/profiles/{rep['id']}",
        headers=admin_h,
        json={"name": "Renamed", "email": "renamed@collagencrm.com"},
    )
    assert resp.status_code == 200
    assert resp.json()["name"] == "Renamed"
    assert client.get(f"/api/profiles/{rep['id']}", headers=admin_h).json()["email"] == "renamed@collagencrm.com"


def test_update_email_to_existing_is_conflict(client, admin_h):
    rep = _new_rep(client, admin_h).json()
    assert client.patch(
        f"/api/profiles/{rep['id']}", headers=admin_h, json={"email": "miles@collagencrm.com"}
    ).status_code == 409


def test_update_password_rehashes(client, admin_h):
    rep = _new_rep(client, admin_h).json()
    client.patch(f"/api/profiles/{rep['id']}", headers=admin_h, json={"password": "brandnew1"})
    assert client.post(
        "/api/auth/login", json={"email": rep["email"], "password": "newrep123"}
    ).status_code == 401
    assert client.post(
        "/api/auth/login", json={"email": rep["email"], "password": "brandnew1"}
    ).status_code == 200


def test_unknown_profile_is_404(client, admin_h):
    assert client.get("/api/profiles/nope", headers=admin_h).status_code == 404
    assert client.patch("/api/profiles/nope", headers=admin_h, json={"name": "x"}).status_code == 404
    assert client.delete("/api/profiles/nope", headers=admin_h).status_code == 404


# --------------------------------------------------------------------------- #
# Deactivation guards
# --------------------------------------------------------------------------- #
def test_deactivate_is_soft_and_blocks_login(client, admin_h):
    rep = _new_rep(client, admin_h).json()
    assert client.delete(f"/api/profiles/{rep['id']}", headers=admin_h).status_code == 204

    still = client.get(f"/api/profiles/{rep['id']}", headers=admin_h)
    assert still.status_code == 200 and still.json()["is_active"] is False
    assert client.post(
        "/api/auth/login", json={"email": rep["email"], "password": "newrep123"}
    ).status_code == 401


def test_deactivated_users_existing_token_stops_working(client, admin_h, auth_header):
    rep = _new_rep(client, admin_h).json()
    tok = client.post(
        "/api/auth/login", json={"email": rep["email"], "password": "newrep123"}
    ).json()["access_token"]
    assert client.get("/api/auth/me", headers=auth_header(tok)).status_code == 200
    client.delete(f"/api/profiles/{rep['id']}", headers=admin_h)
    assert client.get("/api/auth/me", headers=auth_header(tok)).status_code == 401


def test_cannot_deactivate_yourself(client, admin_h):
    resp = client.delete(f"/api/profiles/{ADMIN_ID}", headers=admin_h)
    assert resp.status_code == 422
    assert "your own" in resp.json()["detail"].lower()


def test_sole_admin_cannot_demote_themselves(client, admin_h):
    # seed has exactly one admin; demoting it would leave zero
    resp = client.patch(f"/api/profiles/{ADMIN_ID}", headers=admin_h, json={"role": "rep"})
    assert resp.status_code == 422
    assert "last active admin" in resp.json()["detail"].lower()


def test_demotion_is_allowed_once_a_second_admin_exists(client, admin_h):
    second = _new_rep(client, admin_h, email="admin2@collagencrm.com", role="admin").json()
    # now two admins - the seed admin may step down
    resp = client.patch(f"/api/profiles/{ADMIN_ID}", headers=admin_h, json={"role": "rep"})
    assert resp.status_code == 200
    assert resp.json()["role"] == "rep"
    assert second["role"] == "admin"


def test_deactivated_rep_cannot_be_assigned_new_sales(client, admin_h, db):
    rep = _new_rep(client, admin_h).json()
    client.delete(f"/api/profiles/{rep['id']}", headers=admin_h)
    customer_id = db.customers.list_customers()[0]["id"]
    product_id = db.products.list()[0]["id"]
    resp = client.post(
        "/api/sales",
        headers=admin_h,
        json={"product_id": product_id, "customer_id": customer_id, "quantity": 1, "rep_id": rep["id"]},
    )
    assert resp.status_code == 422


def test_reactivate_via_patch(client, admin_h):
    rep = _new_rep(client, admin_h).json()
    client.delete(f"/api/profiles/{rep['id']}", headers=admin_h)
    resp = client.patch(f"/api/profiles/{rep['id']}", headers=admin_h, json={"is_active": True})
    assert resp.status_code == 200 and resp.json()["is_active"] is True
    assert client.post(
        "/api/auth/login", json={"email": rep["email"], "password": "newrep123"}
    ).status_code == 200
