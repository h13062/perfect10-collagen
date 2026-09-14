"""Manual commission adjustments (bonuses / deductions)."""
from __future__ import annotations

import pytest

from app.seed import ADMIN_ID, REP_DANA, REP_MILES

WIDE = {"date_from": "2000-01-01", "date_to": "2100-01-01"}


@pytest.fixture
def h(admin_token, auth_header):
    return auth_header(admin_token)


@pytest.fixture
def rep_h(rep_token, auth_header):
    return auth_header(rep_token)


def _add(client, h, **over):
    body = {"rep_id": REP_DANA, "amount": 250.0, "reason": "Q3 spiff", "effective_date": "2099-06-15"}
    body.update(over)
    return client.post("/api/commission/adjustments", headers=h, json=body)


def test_all_write_routes_require_admin(client, rep_h):
    assert client.get("/api/commission/adjustments", headers=rep_h).status_code == 403
    assert _add(client, rep_h).status_code == 403
    assert client.get("/api/commission/adjustments").status_code == 401


def test_create_list_and_delete(client, h):
    created = _add(client, h).json()
    assert created["rep_name"] == "Dana Cruz"
    assert created["amount"] == 250.0
    assert created["created_by"] == ADMIN_ID

    listed = client.get("/api/commission/adjustments", headers=h).json()
    assert [a["id"] for a in listed] == [created["id"]]

    assert client.delete(f"/api/commission/adjustments/{created['id']}", headers=h).status_code == 204
    assert client.get("/api/commission/adjustments", headers=h).json() == []


def test_zero_amount_and_unknown_rep_are_rejected(client, h):
    assert _add(client, h, amount=0).status_code == 422
    assert _add(client, h, rep_id="nope").status_code == 422
    assert _add(client, h, rep_id=ADMIN_ID).status_code == 422  # admins aren't reps


def test_adjustment_shows_up_in_the_commission_report(client, db, h):
    report = client.get("/api/commission/report", headers=h, params=WIDE).json()
    dana_before = next(r for r in report["rows"] if r["rep_id"] == REP_DANA)

    _add(client, h, amount=300.0)
    _add(client, h, amount=-100.0, reason="Return clawback")

    report = client.get("/api/commission/report", headers=h, params=WIDE).json()
    dana = next(r for r in report["rows"] if r["rep_id"] == REP_DANA)

    assert dana["base_commission"] == dana_before["base_commission"]
    assert dana["adjustments"] == pytest.approx(200.0)
    assert dana["commission"] == pytest.approx(dana_before["base_commission"] + 200.0)
    assert dana["effective_pct"] == pytest.approx(round(dana["commission"] / dana["revenue"] * 100, 2))
    assert report["totals"]["adjustments"] == pytest.approx(200.0)
    assert report["totals"]["commission"] == pytest.approx(
        report["totals"]["base_commission"] + 200.0
    )


def test_adjustment_flows_into_dashboard_totals_and_leaderboard(client, h):
    before = client.get("/api/dashboard", headers=h, params=WIDE).json()
    _add(client, h, rep_id=REP_MILES, amount=500.0)
    after = client.get("/api/dashboard", headers=h, params=WIDE).json()

    assert after["totals"]["commission"] == pytest.approx(before["totals"]["commission"] + 500.0)
    miles_before = next(r for r in before["leaderboard"] if r["rep_id"] == REP_MILES)
    miles_after = next(r for r in after["leaderboard"] if r["rep_id"] == REP_MILES)
    assert miles_after["commission"] == pytest.approx(miles_before["commission"] + 500.0)


def test_report_totals_still_reconcile_with_the_dashboard_with_adjustments(client, h):
    _add(client, h, rep_id=REP_DANA, amount=120.0)
    _add(client, h, rep_id=REP_MILES, amount=-40.0)
    report = client.get("/api/commission/report", headers=h, params=WIDE).json()
    dash = client.get("/api/dashboard", headers=h, params=WIDE).json()
    assert report["totals"]["commission"] == pytest.approx(dash["totals"]["commission"])


def test_period_and_rep_filters(client, h):
    _add(client, h, rep_id=REP_DANA, amount=100.0, effective_date="2099-06-15")
    _add(client, h, rep_id=REP_MILES, amount=100.0, effective_date="2099-09-15")

    june = client.get(
        "/api/commission/adjustments", headers=h,
        params={"date_from": "2099-06-01", "date_to": "2099-06-30"},
    ).json()
    assert [a["rep_id"] for a in june] == [REP_DANA]

    mine = client.get(
        "/api/commission/adjustments", headers=h, params={"rep_id": REP_MILES}
    ).json()
    assert [a["rep_id"] for a in mine] == [REP_MILES]

    # a report window that excludes an adjustment must not count it
    narrow = client.get(
        "/api/commission/report", headers=h,
        params={"date_from": "2099-09-01", "date_to": "2099-09-30", "rep_id": REP_DANA},
    ).json()
    assert narrow["rows"][0]["adjustments"] == 0.0


def test_update_adjustment(client, h):
    created = _add(client, h).json()
    resp = client.patch(
        f"/api/commission/adjustments/{created['id']}", headers=h,
        json={"amount": 75.0, "reason": "corrected"},
    )
    assert resp.status_code == 200
    assert resp.json()["amount"] == 75.0
    assert resp.json()["reason"] == "corrected"
    assert client.patch(
        "/api/commission/adjustments/nope", headers=h, json={"amount": 1.0}
    ).status_code == 404
