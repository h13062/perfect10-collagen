"""Admin-editable commission tier schedule."""
from __future__ import annotations

import pytest

from app.seed import REP_MILES
from app.services.commission import describe_tiers

DEFAULT = describe_tiers()
CLEAN_MONTH = "2099-05"


@pytest.fixture
def h(admin_token, auth_header):
    return auth_header(admin_token)


@pytest.fixture
def rep_h(rep_token, auth_header):
    return auth_header(rep_token)


def _big_product(db, price=100.0):
    return db.products.create(
        {"sku": "SCHED-1", "name": "Bulk", "cost_price": 1.0, "wholesale_price": price,
         "retail_price": price * 1.4, "stock_qty": 500, "low_stock_threshold": 1, "is_active": True}
    )


def test_seeded_schedule_is_the_default(client, h):
    resp = client.get("/api/commission/tiers", headers=h)
    assert resp.status_code == 200
    assert resp.json() == DEFAULT


def test_replacing_the_schedule_requires_admin(client, rep_h):
    body = {"tiers": [{"to_box": 20, "rate_pct": 5}, {"to_box": None, "rate_pct": 12}]}
    assert client.put("/api/commission/tiers", headers=rep_h, json=body).status_code == 403
    assert client.put("/api/commission/tiers", json=body).status_code == 401


def test_replace_then_read_back(client, h):
    body = {"tiers": [
        {"to_box": 10, "rate_pct": 8},
        {"to_box": 40, "rate_pct": 16},
        {"to_box": None, "rate_pct": 25},
    ]}
    resp = client.put("/api/commission/tiers", headers=h, json=body)
    assert resp.status_code == 200
    assert resp.json() == [
        {"from_box": 1, "to_box": 10, "rate_pct": 8.0},
        {"from_box": 11, "to_box": 40, "rate_pct": 16.0},
        {"from_box": 41, "to_box": None, "rate_pct": 25.0},
    ]
    assert client.get("/api/commission/tiers", headers=h).json() == resp.json()


def test_rows_are_sorted_by_cap_regardless_of_input_order(client, h):
    body = {"tiers": [
        {"to_box": None, "rate_pct": 25},
        {"to_box": 40, "rate_pct": 16},
        {"to_box": 10, "rate_pct": 8},
    ]}
    rows = client.put("/api/commission/tiers", headers=h, json=body).json()
    assert [r["to_box"] for r in rows] == [10, 40, None]


@pytest.mark.parametrize("bad", [
    {"tiers": [{"to_box": 10, "rate_pct": 8}, {"to_box": 40, "rate_pct": 16}]},   # no open tier
    {"tiers": [{"to_box": None, "rate_pct": 8}, {"to_box": None, "rate_pct": 16}]},  # two open tiers
    {"tiers": [{"to_box": 10, "rate_pct": 8}, {"to_box": 10, "rate_pct": 16}, {"to_box": None, "rate_pct": 20}]},  # dup cap
    {"tiers": []},                                                                 # empty
    {"tiers": [{"to_box": 0, "rate_pct": 8}, {"to_box": None, "rate_pct": 16}]},    # cap < 1
    {"tiers": [{"to_box": 10, "rate_pct": 150}, {"to_box": None, "rate_pct": 16}]}, # rate > 100
])
def test_invalid_schedules_are_rejected_and_leave_the_old_one(client, h, bad):
    resp = client.put("/api/commission/tiers", headers=h, json=bad)
    assert resp.status_code == 422
    assert client.get("/api/commission/tiers", headers=h).json() == DEFAULT


def test_reset_restores_the_default(client, h):
    client.put("/api/commission/tiers", headers=h, json={
        "tiers": [{"to_box": 5, "rate_pct": 1}, {"to_box": None, "rate_pct": 2}]
    })
    resp = client.post("/api/commission/tiers/reset", headers=h)
    assert resp.status_code == 200
    assert resp.json() == DEFAULT


def test_reset_requires_admin(client, rep_h):
    assert client.post("/api/commission/tiers/reset", headers=rep_h).status_code == 403


def test_edited_schedule_flows_through_to_commission(client, db, h):
    """A logged sale's commission follows the live schedule, recomputed on read."""
    customer_id = db.customers.list_customers()[0]["id"]
    product = _big_product(db)  # $100 / box

    client.put("/api/commission/tiers", headers=h, json={
        "tiers": [{"to_box": 20, "rate_pct": 50}, {"to_box": None, "rate_pct": 100}]
    })
    sale = client.post("/api/sales", headers=h, json={
        "product_id": product["id"], "customer_id": customer_id, "quantity": 25,
        "rep_id": REP_MILES, "sale_date": f"{CLEAN_MONTH}-10",
    }).json()
    # 20 boxes @ 50% of $100 + 5 boxes @ 100% of $100
    assert sale["commission_amount"] == pytest.approx(20 * 50 + 5 * 100)

    # Reset and the same sale re-tiers to the default schedule.
    client.post("/api/commission/tiers/reset", headers=h)
    reread = client.get(f"/api/sales/{sale['id']}", headers=h).json()
    assert reread["commission_amount"] == pytest.approx(15 * 10 + 10 * 15)
