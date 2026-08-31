"""Sprint 2 test checkpoint: customer CRUD."""
from __future__ import annotations

import pytest

from app.seed import REP_DANA, ADMIN_ID


@pytest.fixture
def h(admin_token, auth_header):
    return auth_header(admin_token)


def test_list_requires_auth(client):
    assert client.get("/api/customers").status_code == 401


def test_list_returns_active_seed_customers(client, h):
    resp = client.get("/api/customers", headers=h)
    assert resp.status_code == 200
    body = resp.json()
    assert len(body) == 11
    assert all(c["is_active"] for c in body)


def test_list_filters_by_assigned_rep(client, h):
    resp = client.get("/api/customers", headers=h, params={"assigned_rep_id": REP_DANA})
    assert resp.status_code == 200
    assert resp.json()
    assert all(c["assigned_rep_id"] == REP_DANA for c in resp.json())


def test_list_search_matches_name(client, h):
    resp = client.get("/api/customers", headers=h, params={"search": "harbor"})
    assert resp.status_code == 200
    assert [c["name"] for c in resp.json()] == ["Harbor Fitness Club"]


def test_create_customer(client, h):
    resp = client.post(
        "/api/customers",
        headers=h,
        json={"name": "New Clinic", "email": "hi@newclinic.com", "phone": "555", "assigned_rep_id": REP_DANA},
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["id"]
    assert body["is_active"] is True
    assert body["assigned_rep_id"] == REP_DANA


def test_create_customer_without_rep_is_allowed(client, h):
    resp = client.post("/api/customers", headers=h, json={"name": "Solo"})
    assert resp.status_code == 201
    assert resp.json()["assigned_rep_id"] is None


def test_create_customer_with_unknown_rep_is_rejected(client, h):
    resp = client.post(
        "/api/customers", headers=h, json={"name": "Bad", "assigned_rep_id": "no-such-rep"}
    )
    assert resp.status_code == 422


def test_create_customer_rejects_admin_as_rep(client, h):
    resp = client.post(
        "/api/customers", headers=h, json={"name": "Bad", "assigned_rep_id": ADMIN_ID}
    )
    assert resp.status_code == 422


def test_get_customer_by_id(client, h):
    created = client.post("/api/customers", headers=h, json={"name": "Lookup"}).json()
    resp = client.get(f"/api/customers/{created['id']}", headers=h)
    assert resp.status_code == 200
    assert resp.json()["name"] == "Lookup"


def test_get_unknown_customer_is_404(client, h):
    assert client.get("/api/customers/nope", headers=h).status_code == 404


def test_update_customer_persists(client, h):
    created = client.post("/api/customers", headers=h, json={"name": "Before"}).json()
    resp = client.patch(
        f"/api/customers/{created['id']}",
        headers=h,
        json={"name": "After", "notes": "VIP"},
    )
    assert resp.status_code == 200
    assert resp.json()["name"] == "After"
    # persists for the rest of the session
    again = client.get(f"/api/customers/{created['id']}", headers=h)
    assert again.json() == resp.json()


def test_update_unknown_customer_is_404(client, h):
    assert client.patch("/api/customers/nope", headers=h, json={"name": "x"}).status_code == 404


def test_update_customer_with_bad_rep_is_rejected(client, h):
    created = client.post("/api/customers", headers=h, json={"name": "C"}).json()
    resp = client.patch(
        f"/api/customers/{created['id']}", headers=h, json={"assigned_rep_id": "ghost"}
    )
    assert resp.status_code == 422


def test_delete_customer_is_soft(client, h):
    created = client.post("/api/customers", headers=h, json={"name": "Doomed"}).json()
    cid = created["id"]

    assert client.delete(f"/api/customers/{cid}", headers=h).status_code == 204

    # gone from the default list
    listed = client.get("/api/customers", headers=h).json()
    assert cid not in {c["id"] for c in listed}

    # still visible with include_inactive, and still fetchable by id
    with_inactive = client.get(
        "/api/customers", headers=h, params={"include_inactive": True}
    ).json()
    assert cid in {c["id"] for c in with_inactive}

    still_there = client.get(f"/api/customers/{cid}", headers=h)
    assert still_there.status_code == 200
    assert still_there.json()["is_active"] is False


def test_delete_unknown_customer_is_404(client, h):
    assert client.delete("/api/customers/nope", headers=h).status_code == 404


def test_reps_can_manage_customers_too(client, rep_token, auth_header):
    h = auth_header(rep_token)
    created = client.post("/api/customers", headers=h, json={"name": "Rep Made"})
    assert created.status_code == 201
    assert client.patch(
        f"/api/customers/{created.json()['id']}", headers=h, json={"phone": "999"}
    ).status_code == 200
