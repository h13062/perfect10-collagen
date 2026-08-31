"""Sprint 4 test checkpoint: dashboard aggregation math vs. independent sums."""
from __future__ import annotations

from datetime import date

import pytest

from app.seed import REP_MILES
from app.services import sales_service

WIDE = {"date_from": "2000-01-01", "date_to": "2100-01-01"}


@pytest.fixture
def h(admin_token, auth_header):
    return auth_header(admin_token)


def _independent_totals(db):
    sales = db.sales.list()
    revenue = round(sum(sales_service.line_total(s) for s in sales) + 1e-9, 2)
    cost = round(sum(sales_service.line_cost(s) for s in sales) + 1e-9, 2)
    commission = round(sum(sales_service.commission_amount_for_sale(db, s) for s in sales) + 1e-9, 2)
    return {
        "revenue": revenue,
        "cost": cost,
        "profit": round(revenue - cost + 1e-9, 2),
        "commission": commission,
        "units": sum(s["quantity"] for s in sales),
        "orders": len({s["order_id"] for s in sales}),
        "sales_count": len(sales),
    }


def test_dashboard_requires_auth(client):
    assert client.get("/api/dashboard").status_code == 401


def test_totals_match_an_independent_sum_over_seed_data(client, db, h):
    resp = client.get("/api/dashboard", headers=h, params=WIDE)
    assert resp.status_code == 200
    assert resp.json()["totals"] == _independent_totals(db)


def test_revenue_series_covers_every_day_and_reconciles(client, db, h):
    # a bounded window that still contains every seed sale (all within ~21 days)
    start = (date.today().replace(day=1))
    params = {"date_from": start.isoformat(), "date_to": date.today().isoformat()}
    body = client.get("/api/dashboard", headers=h, params=params).json()
    series = body["revenue_series"]
    assert len(series) == (date.today() - start).days + 1
    assert all(len(p["date"]) == 10 for p in series)  # daily granularity
    assert round(sum(p["revenue"] for p in series) + 1e-9, 2) == body["totals"]["revenue"]
    assert sum(p["units"] for p in series) == body["totals"]["units"]


def test_long_windows_roll_the_series_up_to_months(client, h):
    body = client.get("/api/dashboard", headers=h, params=WIDE).json()
    series = body["revenue_series"]
    assert all(len(p["date"]) == 7 for p in series)  # 'YYYY-MM'
    assert round(sum(p["revenue"] for p in series) + 1e-9, 2) == body["totals"]["revenue"]
    assert sum(p["units"] for p in series) == body["totals"]["units"]


def test_leaderboard_is_sorted_and_reconciles(client, db, h):
    body = client.get("/api/dashboard", headers=h, params=WIDE).json()
    lb = body["leaderboard"]
    assert len(lb) == 3  # every seeded rep appears
    assert [r["revenue"] for r in lb] == sorted((r["revenue"] for r in lb), reverse=True)
    assert round(sum(r["revenue"] for r in lb) + 1e-9, 2) == body["totals"]["revenue"]
    assert sum(r["units"] for r in lb) == body["totals"]["units"]

    for row in lb:
        mine = [s for s in db.sales.list() if s["rep_id"] == row["rep_id"]]
        assert row["units"] == sum(s["quantity"] for s in mine)
        assert row["revenue"] == round(sum(sales_service.line_total(s) for s in mine) + 1e-9, 2)


def test_default_period_is_the_current_calendar_month(client, h):
    body = client.get("/api/dashboard", headers=h).json()
    today = date.today()
    assert body["period"]["date_from"] == today.replace(day=1).isoformat()
    assert body["period"]["date_to"] == today.isoformat()


def test_date_filter_narrows_the_result(client, db, h):
    wide = client.get("/api/dashboard", headers=h, params=WIDE).json()["totals"]
    narrow = client.get(
        "/api/dashboard", headers=h, params={"date_from": "3000-01-01", "date_to": "3000-01-31"}
    ).json()["totals"]
    assert narrow["sales_count"] == 0
    assert narrow["revenue"] == 0
    assert wide["sales_count"] > 0


def test_profit_uses_the_cost_snapshotted_at_sale_time(client, db, h):
    customer_id = db.customers.list_customers()[0]["id"]
    product = client.post(
        "/api/products",
        headers=h,
        json={"sku": "DASH-1", "name": "Dash", "cost_price": 10.0,
              "wholesale_price": 100.0, "retail_price": 140.0,
              "stock_qty": 100, "low_stock_threshold": 1},
    ).json()
    client.post(
        "/api/sales",
        headers=h,
        json={"product_id": product["id"], "customer_id": customer_id, "quantity": 5,
              "rep_id": REP_MILES, "sale_date": "2099-09-04"},
    )
    month = {"date_from": "2099-09-01", "date_to": "2099-09-30"}
    before = client.get("/api/dashboard", headers=h, params=month).json()["totals"]
    assert before == {
        "revenue": 500.0, "cost": 50.0, "profit": 450.0, "commission": 50.0,
        "units": 5, "orders": 1, "sales_count": 1,
    }

    client.patch(f"/api/products/{product['id']}", headers=h, json={"cost_price": 999.0})
    after = client.get("/api/dashboard", headers=h, params=month).json()["totals"]
    assert after["cost"] == 50.0
    assert after["profit"] == 450.0
