"""Sprint 2 test checkpoint: product / inventory CRUD."""
from __future__ import annotations

import pytest


@pytest.fixture
def h(admin_token, auth_header):
    return auth_header(admin_token)


@pytest.fixture
def rep_h(rep_token, auth_header):
    return auth_header(rep_token)


def _new_product(client, h, **overrides):
    payload = {
        "sku": "TEST-1",
        "name": "Test Product",
        "cost_price": 5.0,
        "wholesale_price": 8.0,
        "retail_price": 10.0,
        "stock_qty": 50,
        "low_stock_threshold": 10,
    }
    payload.update(overrides)
    return client.post("/api/products", headers=h, json=payload)


def test_list_requires_auth(client):
    assert client.get("/api/products").status_code == 401


def test_list_returns_active_seed_products_sorted_by_sku(client, h):
    resp = client.get("/api/products", headers=h)
    assert resp.status_code == 200
    body = resp.json()
    assert len(body) == 8  # 8 active Marine Collagen flavors (lumiPEARL is inactive)
    assert all(p["sku"].startswith("P10-MC-") for p in body)
    assert [p["sku"] for p in body] == sorted(p["sku"] for p in body)
    assert all("is_low_stock" in p for p in body)


def test_low_stock_route_is_not_shadowed_by_identifier_route(client, h):
    # /products/low-stock must resolve to the static handler, not get(identifier="low-stock")
    resp = client.get("/api/products/low-stock", headers=h)
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)
    for p in resp.json():
        assert p["stock_qty"] <= p["low_stock_threshold"]
        assert p["is_low_stock"] is True


def test_get_by_id_and_by_sku(client, h):
    listed = client.get("/api/products", headers=h).json()
    one = listed[0]
    by_id = client.get(f"/api/products/{one['id']}", headers=h)
    by_sku = client.get(f"/api/products/{one['sku']}", headers=h)
    assert by_id.status_code == by_sku.status_code == 200
    assert by_id.json()["id"] == by_sku.json()["id"] == one["id"]


def test_get_unknown_product_is_404(client, h):
    assert client.get("/api/products/nope", headers=h).status_code == 404


def test_create_product(client, h):
    resp = _new_product(client, h, sku="COL-NEW-1", stock_qty=3, low_stock_threshold=5)
    assert resp.status_code == 201
    body = resp.json()
    assert body["id"]
    assert body["is_active"] is True
    assert body["is_low_stock"] is True  # 3 <= 5
    assert body["wholesale_price"] == 8.0 and body["retail_price"] == 10.0


def test_create_product_requires_both_prices(client, h):
    payload = {"sku": "NOPRICE-1", "name": "x", "cost_price": 5.0, "retail_price": 10.0}
    assert client.post("/api/products", headers=h, json=payload).status_code == 422


def test_create_duplicate_sku_is_conflict(client, h):
    assert _new_product(client, h, sku="DUP-1").status_code == 201
    dup = _new_product(client, h, sku="dup-1", name="Other")
    assert dup.status_code == 409


def test_update_product_price_persists(client, h):
    created = _new_product(client, h, sku="UP-1").json()
    resp = client.patch(
        f"/api/products/{created['id']}", headers=h, json={"wholesale_price": 99.0, "retail_price": 140.0}
    )
    assert resp.status_code == 200
    assert resp.json()["wholesale_price"] == 99.0
    again = client.get(f"/api/products/{created['id']}", headers=h).json()
    assert again["wholesale_price"] == 99.0 and again["retail_price"] == 140.0


def test_update_to_existing_sku_is_conflict(client, h):
    a = _new_product(client, h, sku="A-1").json()
    _new_product(client, h, sku="B-1")
    resp = client.patch(f"/api/products/{a['id']}", headers=h, json={"sku": "B-1"})
    assert resp.status_code == 409


def test_lowering_stock_flips_low_stock_flag(client, h):
    created = _new_product(client, h, sku="LS-1", stock_qty=100, low_stock_threshold=20).json()
    assert created["is_low_stock"] is False
    resp = client.patch(f"/api/products/{created['id']}", headers=h, json={"stock_qty": 5})
    assert resp.json()["is_low_stock"] is True


def test_restock_increases_stock_and_recomputes_flag(client, h):
    created = _new_product(client, h, sku="RS-1", stock_qty=2, low_stock_threshold=10).json()
    assert created["is_low_stock"] is True
    resp = client.post(f"/api/products/{created['id']}/restock", headers=h, json={"quantity": 50})
    assert resp.status_code == 200
    assert resp.json()["stock_qty"] == 52
    assert resp.json()["is_low_stock"] is False


def test_restock_rejects_non_positive_quantity(client, h):
    created = _new_product(client, h, sku="RS-2").json()
    assert client.post(
        f"/api/products/{created['id']}/restock", headers=h, json={"quantity": 0}
    ).status_code == 422


def test_restock_unknown_product_is_404(client, h):
    assert client.post(
        "/api/products/nope/restock", headers=h, json={"quantity": 5}
    ).status_code == 404


def test_delete_product_is_soft(client, h):
    created = _new_product(client, h, sku="DEL-1").json()
    pid = created["id"]
    assert client.delete(f"/api/products/{pid}", headers=h).status_code == 204

    listed = client.get("/api/products", headers=h).json()
    assert pid not in {p["id"] for p in listed}

    with_inactive = client.get(
        "/api/products", headers=h, params={"include_inactive": True}
    ).json()
    assert pid in {p["id"] for p in with_inactive}

    still = client.get(f"/api/products/{pid}", headers=h)
    assert still.status_code == 200
    assert still.json()["is_active"] is False


def test_delete_unknown_product_is_404(client, h):
    assert client.delete("/api/products/nope", headers=h).status_code == 404


def test_low_stock_query_param_on_main_list(client, h):
    resp = client.get("/api/products", headers=h, params={"low_stock": True})
    assert resp.status_code == 200
    for p in resp.json():
        assert p["is_low_stock"] is True


# --------------------------------------------------------------------------- #
# Inventory is admin-managed: a rep can read but not add/edit/restock/deactivate
# --------------------------------------------------------------------------- #
def test_rep_can_read_products(client, rep_h):
    assert client.get("/api/products", headers=rep_h).status_code == 200
    assert client.get("/api/products/low-stock", headers=rep_h).status_code == 200
    one = client.get("/api/products", headers=rep_h).json()[0]
    assert client.get(f"/api/products/{one['id']}", headers=rep_h).status_code == 200


def test_rep_cannot_create_product(client, rep_h):
    resp = _new_product(client, rep_h, sku="REP-NEW-1")
    assert resp.status_code == 403


def test_rep_cannot_update_product(client, h, rep_h):
    created = _new_product(client, h, sku="REP-UP-1").json()
    resp = client.patch(
        f"/api/products/{created['id']}", headers=rep_h, json={"wholesale_price": 1.0}
    )
    assert resp.status_code == 403


def test_rep_cannot_restock_product(client, h, rep_h):
    created = _new_product(client, h, sku="REP-RS-1").json()
    resp = client.post(
        f"/api/products/{created['id']}/restock", headers=rep_h, json={"quantity": 5}
    )
    assert resp.status_code == 403


def test_rep_cannot_deactivate_product(client, h, rep_h):
    created = _new_product(client, h, sku="REP-DEL-1").json()
    assert client.delete(f"/api/products/{created['id']}", headers=rep_h).status_code == 403
