"""Admin-only demo helper: POST /api/dev/generate-sales."""
from __future__ import annotations

from datetime import date

import pytest

from app.seed import ADMIN_ID, REP_MILES


@pytest.fixture
def h(admin_token, auth_header):
    return auth_header(admin_token)


@pytest.fixture
def rep_h(rep_token, auth_header):
    return auth_header(rep_token)


def test_requires_admin(client, rep_h):
    assert client.post("/api/dev/generate-sales", headers=rep_h, json={}).status_code == 403
    assert client.post("/api/dev/generate-sales", json={}).status_code == 401


def test_generates_history_for_one_rep(client, db, h):
    before = len(db.sales.list())
    resp = client.post(
        "/api/dev/generate-sales", headers=h,
        json={"rep_id": REP_MILES, "months": 2, "seed": 7},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["created"] > 0
    assert body["rep_ids"] == [REP_MILES]

    new_rows = db.sales.list()
    assert len(new_rows) == before + body["created"]
    added = sorted(new_rows, key=lambda s: s["created_at"])[-body["created"]:]
    assert all(s["rep_id"] == REP_MILES for s in added)
    lo, hi = body["period"]["date_from"], body["period"]["date_to"]
    assert all(lo <= s["sale_date"] <= hi for s in added)
    assert hi == date.today().isoformat()


def test_no_rep_id_covers_every_active_rep(client, db, h):
    resp = client.post("/api/dev/generate-sales", headers=h, json={"months": 1, "seed": 1})
    assert resp.status_code == 200
    assert len(resp.json()["rep_ids"]) == 3


def test_seed_makes_it_reproducible(client, h):
    a = client.post("/api/dev/generate-sales", headers=h, json={"rep_id": REP_MILES, "seed": 99}).json()
    b = client.post("/api/dev/generate-sales", headers=h, json={"rep_id": REP_MILES, "seed": 99}).json()
    assert a["created"] == b["created"]


def test_unknown_or_non_rep_is_rejected(client, h):
    assert client.post(
        "/api/dev/generate-sales", headers=h, json={"rep_id": "nope"}
    ).status_code == 422
    assert client.post(
        "/api/dev/generate-sales", headers=h, json={"rep_id": ADMIN_ID}
    ).status_code == 422


def test_respects_stock_and_never_goes_negative(client, db, h):
    for _ in range(4):
        client.post("/api/dev/generate-sales", headers=h, json={"months": 6})
    assert all(p["stock_qty"] >= 0 for p in db.products.list())


def test_generated_sales_reconcile_in_the_dashboard(client, h):
    wide = {"date_from": "2000-01-01", "date_to": "2100-01-01"}
    before = client.get("/api/dashboard", headers=h, params=wide).json()["totals"]
    client.post("/api/dev/generate-sales", headers=h, json={"rep_id": REP_MILES, "months": 1, "seed": 3})
    after = client.get("/api/dashboard", headers=h, params=wide).json()["totals"]
    assert after["sales_count"] > before["sales_count"]
    assert after["revenue"] > before["revenue"]
