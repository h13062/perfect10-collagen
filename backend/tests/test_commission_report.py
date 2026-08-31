"""Sprint 4 test checkpoint: commission report vs. independent sums."""
from __future__ import annotations

import pytest

from app.seed import REP_MILES
from app.services import sales_service

WIDE = {"date_from": "2000-01-01", "date_to": "2100-01-01"}


@pytest.fixture
def h(admin_token, auth_header):
    return auth_header(admin_token)


def _log(client, h, product_id, customer_id, qty, rep_id, sale_date):
    return client.post(
        "/api/sales",
        headers=h,
        json={"product_id": product_id, "customer_id": customer_id, "quantity": qty,
              "rep_id": rep_id, "sale_date": sale_date},
    )


def test_report_requires_auth(client):
    assert client.get("/api/commission/report").status_code == 401


def test_rows_match_an_independent_sum(client, db, h):
    body = client.get("/api/commission/report", headers=h, params=WIDE).json()
    assert len(body["rows"]) == 3

    for row in body["rows"]:
        mine = [s for s in db.sales.list() if s["rep_id"] == row["rep_id"]]
        expected_comm = round(
            sum(sales_service.commission_amount_for_sale(db, s) for s in mine) + 1e-9, 2
        )
        assert row["commission"] == expected_comm
        assert row["units"] == sum(s["quantity"] for s in mine)
        assert row["sales_count"] == len(mine)
        if row["revenue"]:
            assert row["effective_pct"] == round(row["commission"] / row["revenue"] * 100 + 1e-9, 2)


def test_totals_reconcile_with_rows_and_with_the_dashboard(client, h):
    report = client.get("/api/commission/report", headers=h, params=WIDE).json()
    assert report["totals"]["commission"] == round(
        sum(r["commission"] for r in report["rows"]) + 1e-9, 2
    )
    dash = client.get("/api/dashboard", headers=h, params=WIDE).json()
    assert report["totals"]["commission"] == dash["totals"]["commission"]
    assert report["totals"]["revenue"] == dash["totals"]["revenue"]


def test_rep_filter_returns_only_that_rep(client, h):
    body = client.get(
        "/api/commission/report", headers=h, params={**WIDE, "rep_id": REP_MILES}
    ).json()
    assert [r["rep_id"] for r in body["rows"]] == [REP_MILES]


def test_rows_sorted_by_commission_desc(client, h):
    rows = client.get("/api/commission/report", headers=h, params=WIDE).json()["rows"]
    assert [r["commission"] for r in rows] == sorted(
        (r["commission"] for r in rows), reverse=True
    )


def test_controlled_marginal_scenario(client, db, h):
    customer_id = db.customers.list_customers()[0]["id"]
    product = client.post(
        "/api/products",
        headers=h,
        json={"sku": "REP-1", "name": "Rep", "cost_price": 1.0,
              "wholesale_price": 100.0, "retail_price": 150.0,
              "stock_qty": 200, "low_stock_threshold": 1},
    ).json()
    # 60 boxes in one clean month: 15@10% + 34@15% + 11@22% of $100/box
    _log(client, h, product["id"], customer_id, 60, REP_MILES, "2099-11-03")
    expected = 15 * 10 + 34 * 15 + 11 * 22  # 902

    month = {"date_from": "2099-11-01", "date_to": "2099-11-30", "rep_id": REP_MILES}
    row = client.get("/api/commission/report", headers=h, params=month).json()["rows"][0]
    assert row["units"] == 60
    assert row["revenue"] == 6000.0
    assert row["commission"] == pytest.approx(expected)
    assert row["effective_pct"] == pytest.approx(round(expected / 6000 * 100, 2))
