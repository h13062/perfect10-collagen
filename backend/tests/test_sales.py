"""Sprint 3 test checkpoint: sales logging, stock rules, marginal commission."""
from __future__ import annotations

import pytest

from app.seed import ADMIN_ID, REP_DANA, REP_MILES

# A month with no seeded sales, so month-to-date box counts start at zero.
CLEAN_MONTH = "2099-03"


@pytest.fixture
def admin_h(admin_token, auth_header):
    return auth_header(admin_token)


@pytest.fixture
def rep_h(rep_token, auth_header):
    return auth_header(rep_token)


@pytest.fixture
def a_customer(db):
    return db.customers.list_customers()[0]["id"]


@pytest.fixture
def a_product(db):
    return next(p for p in db.products.list() if p["stock_qty"] > 20)


def _log(client, headers, product_id, customer_id, quantity, **extra):
    body = {"product_id": product_id, "customer_id": customer_id, "quantity": quantity}
    body.update(extra)
    return client.post("/api/sales", headers=headers, json=body)


def _big_product(db, stock=500, price=100.0):
    # `price` is the wholesale price — what a sale books at.
    return db.products.create(
        {"sku": f"BIG-{stock}-{price}", "name": "Bulk", "cost_price": 1.0,
         "wholesale_price": price, "retail_price": price * 1.4,
         "stock_qty": stock, "low_stock_threshold": 1, "is_active": True}
    )


# --------------------------------------------------------------------------- #
# Auth
# --------------------------------------------------------------------------- #
def test_list_requires_auth(client):
    assert client.get("/api/sales").status_code == 401


# --------------------------------------------------------------------------- #
# Stock decrement + insufficient-stock rejection
# --------------------------------------------------------------------------- #
def test_logging_a_sale_decrements_stock(client, db, rep_h, a_customer, a_product):
    before = a_product["stock_qty"]
    resp = _log(client, rep_h, a_product["id"], a_customer, 5)
    assert resp.status_code == 201
    assert db.products.get(a_product["id"])["stock_qty"] == before - 5


def test_insufficient_stock_is_rejected_and_changes_nothing(
    client, db, rep_h, a_customer, a_product
):
    before = a_product["stock_qty"]
    sales_before = len(db.sales.list())
    resp = _log(client, rep_h, a_product["id"], a_customer, before + 1)
    assert resp.status_code == 409
    assert "stock" in resp.json()["detail"].lower()
    assert db.products.get(a_product["id"])["stock_qty"] == before
    assert len(db.sales.list()) == sales_before


def test_exact_stock_is_allowed(client, db, rep_h, a_customer):
    product = _big_product(db, stock=7, price=3.0)
    resp = _log(client, rep_h, product["sku"], a_customer, 7)
    assert resp.status_code == 201
    assert db.products.get(product["id"])["stock_qty"] == 0


# --------------------------------------------------------------------------- #
# Price snapshot
# --------------------------------------------------------------------------- #
def test_unit_price_is_snapshotted_at_sale_time(client, db, rep_h, admin_h, a_customer, a_product):
    resp = _log(client, rep_h, a_product["id"], a_customer, 2)
    sale = resp.json()
    # a sale books at the wholesale price
    assert sale["unit_price"] == a_product["wholesale_price"]
    assert sale["line_total"] == pytest.approx(a_product["wholesale_price"] * 2, rel=1e-6)

    client.patch(f"/api/products/{a_product['id']}", headers=admin_h, json={"wholesale_price": 999.0})

    refetched = client.get(f"/api/sales/{sale['id']}", headers=rep_h).json()
    assert refetched["unit_price"] == a_product["wholesale_price"]
    assert refetched["line_total"] == sale["line_total"]


def test_sale_books_at_wholesale_not_retail(client, db, rep_h, a_customer, a_product):
    assert a_product["wholesale_price"] != a_product["retail_price"]
    sale = _log(client, rep_h, a_product["id"], a_customer, 1).json()
    assert sale["unit_price"] == a_product["wholesale_price"]


# --------------------------------------------------------------------------- #
# Marginal commission schedule
# --------------------------------------------------------------------------- #
def test_first_15_boxes_of_the_month_pay_10_percent(client, db, admin_h, a_customer):
    product = _big_product(db)  # $100/unit
    sale = _log(
        client, admin_h, product["id"], a_customer, 15,
        rep_id=REP_MILES, sale_date=f"{CLEAN_MONTH}-05",
    ).json()
    assert sale["commission_amount"] == pytest.approx(15 * 100 * 0.10)  # 150.00
    assert sale["commission_pct"] == pytest.approx(10.0)


def test_later_boxes_in_the_month_cross_into_higher_tiers(client, db, admin_h, a_customer):
    product = _big_product(db)
    _log(client, admin_h, product["id"], a_customer, 15, rep_id=REP_MILES, sale_date=f"{CLEAN_MONTH}-05")
    second = _log(
        client, admin_h, product["id"], a_customer, 10,
        rep_id=REP_MILES, sale_date=f"{CLEAN_MONTH}-06",
    ).json()
    # month-to-date was 15, so these 10 boxes are all in the 16-49 tier
    assert second["commission_amount"] == pytest.approx(10 * 100 * 0.15)  # 150.00
    assert second["commission_pct"] == pytest.approx(15.0)


def test_commission_is_marginal_within_a_single_sale(client, db, admin_h, a_customer):
    product = _big_product(db)
    sale = _log(
        client, admin_h, product["id"], a_customer, 30,
        rep_id=REP_MILES, sale_date=f"{CLEAN_MONTH}-05",
    ).json()
    # 15 @ 10% + 15 @ 15%
    assert sale["commission_amount"] == pytest.approx(15 * 100 * 0.10 + 15 * 100 * 0.15)  # 375


def test_each_month_starts_a_fresh_tier_count(client, db, admin_h, a_customer):
    product = _big_product(db)
    _log(client, admin_h, product["id"], a_customer, 40, rep_id=REP_MILES, sale_date="2099-03-10")
    april = _log(
        client, admin_h, product["id"], a_customer, 10,
        rep_id=REP_MILES, sale_date="2099-04-02",
    ).json()
    assert april["commission_amount"] == pytest.approx(10 * 100 * 0.10)  # back to tier 1


def test_deleting_an_earlier_sale_lowers_a_later_sales_commission(client, db, admin_h, a_customer):
    product = _big_product(db)
    first = _log(client, admin_h, product["id"], a_customer, 15, rep_id=REP_MILES, sale_date="2099-03-05").json()
    second = _log(client, admin_h, product["id"], a_customer, 10, rep_id=REP_MILES, sale_date="2099-03-09").json()
    assert second["commission_amount"] == pytest.approx(10 * 100 * 0.15)

    client.delete(f"/api/sales/{first['id']}", headers=admin_h)

    reread = client.get(f"/api/sales/{second['id']}", headers=admin_h).json()
    assert reread["commission_amount"] == pytest.approx(10 * 100 * 0.10)  # now the first 10 boxes


# --------------------------------------------------------------------------- #
# Rep attribution
# --------------------------------------------------------------------------- #
def test_rep_sale_defaults_to_the_acting_rep_when_rep_id_omitted(
    client, rep_h, a_customer, a_product
):
    resp = _log(client, rep_h, a_product["id"], a_customer, 1)
    assert resp.status_code == 201
    assert resp.json()["rep_id"] == REP_DANA


def test_rep_naming_themselves_is_a_no_op(client, rep_h, a_customer, a_product):
    resp = _log(client, rep_h, a_product["id"], a_customer, 1, rep_id=REP_DANA)
    assert resp.status_code == 201
    assert resp.json()["rep_id"] == REP_DANA


def test_rep_cannot_log_a_sale_for_another_rep(client, db, rep_h, a_customer, a_product):
    # Sprint 6 (QR attribution): scanning another rep's code must not silently
    # attribute the sale to the scanner - the API rejects it outright.
    before = len(db.sales.list())
    resp = _log(client, rep_h, a_product["id"], a_customer, 1, rep_id=REP_MILES)
    assert resp.status_code == 403
    assert "another rep" in resp.json()["detail"].lower()
    assert len(db.sales.list()) == before


def test_admin_must_specify_a_rep(client, admin_h, a_customer, a_product):
    assert _log(client, admin_h, a_product["id"], a_customer, 1).status_code == 422


def test_admin_sale_with_valid_rep_is_attributed_to_that_rep(client, admin_h, a_customer, a_product):
    resp = _log(client, admin_h, a_product["id"], a_customer, 1, rep_id=REP_MILES)
    assert resp.status_code == 201
    assert resp.json()["rep_id"] == REP_MILES


def test_admin_sale_with_non_rep_id_is_rejected(client, admin_h, a_customer, a_product):
    assert _log(client, admin_h, a_product["id"], a_customer, 1, rep_id=ADMIN_ID).status_code == 422


# --------------------------------------------------------------------------- #
# Referential checks
# --------------------------------------------------------------------------- #
def test_unknown_product_is_404(client, rep_h, a_customer):
    assert _log(client, rep_h, "no-such", a_customer, 1).status_code == 404


def test_unknown_customer_is_404(client, rep_h, a_product):
    assert _log(client, rep_h, a_product["id"], "no-such", 1).status_code == 404


def test_inactive_product_cannot_be_sold(client, db, rep_h, a_customer, a_product):
    db.products.update(a_product["id"], {"is_active": False})
    assert _log(client, rep_h, a_product["id"], a_customer, 1).status_code == 422


def test_inactive_customer_cannot_be_sold_to(client, db, rep_h, a_customer, a_product):
    db.customers.update(a_customer, {"is_active": False})
    assert _log(client, rep_h, a_product["id"], a_customer, 1).status_code == 422


def test_product_can_be_referenced_by_sku(client, rep_h, a_customer, a_product):
    resp = _log(client, rep_h, a_product["sku"], a_customer, 1)
    assert resp.status_code == 201
    assert resp.json()["product_id"] == a_product["id"]
    assert resp.json()["product_sku"] == a_product["sku"]


# --------------------------------------------------------------------------- #
# Filters + detail shape
# --------------------------------------------------------------------------- #
def test_list_filters_by_rep_customer_product_and_date(client, admin_h, db):
    customers = db.customers.list_customers()
    products = [p for p in db.products.list() if p["stock_qty"] > 10]
    _log(client, admin_h, products[0]["id"], customers[0]["id"], 1, rep_id=REP_DANA, sale_date="2099-01-10")
    _log(client, admin_h, products[1]["id"], customers[1]["id"], 1, rep_id=REP_MILES, sale_date="2099-02-20")

    by_rep = client.get("/api/sales", headers=admin_h, params={"rep_id": REP_DANA}).json()
    assert by_rep and all(s["rep_id"] == REP_DANA for s in by_rep)

    by_cust = client.get(
        "/api/sales", headers=admin_h, params={"customer_id": customers[1]["id"]}
    ).json()
    assert by_cust and all(s["customer_id"] == customers[1]["id"] for s in by_cust)

    windowed = client.get(
        "/api/sales", headers=admin_h, params={"date_from": "2099-01-01", "date_to": "2099-01-31"}
    ).json()
    assert [s["sale_date"] for s in windowed] == ["2099-01-10"]


def test_list_returns_resolved_names_and_computed_fields(client, admin_h):
    row = client.get("/api/sales", headers=admin_h).json()[0]
    assert row["product_name"] and row["customer_name"] and row["rep_name"]
    assert {"line_total", "commission_amount", "commission_pct"} <= row.keys()


# --------------------------------------------------------------------------- #
# Update / delete (remaining CRUD verbs)
# --------------------------------------------------------------------------- #
def test_delete_sale_restores_stock(client, db, rep_h, a_customer, a_product):
    before = a_product["stock_qty"]
    sale = _log(client, rep_h, a_product["id"], a_customer, 4).json()
    assert db.products.get(a_product["id"])["stock_qty"] == before - 4

    assert client.delete(f"/api/sales/{sale['id']}", headers=rep_h).status_code == 204
    assert db.products.get(a_product["id"])["stock_qty"] == before
    assert client.get(f"/api/sales/{sale['id']}", headers=rep_h).status_code == 404


def test_update_quantity_adjusts_stock(client, db, rep_h, a_customer, a_product):
    before = a_product["stock_qty"]
    sale = _log(client, rep_h, a_product["id"], a_customer, 3).json()
    resp = client.patch(f"/api/sales/{sale['id']}", headers=rep_h, json={"quantity": 5})
    assert resp.status_code == 200
    assert resp.json()["quantity"] == 5
    assert db.products.get(a_product["id"])["stock_qty"] == before - 5


def test_update_quantity_beyond_stock_is_rejected(client, db, rep_h, a_customer):
    product = _big_product(db, stock=10, price=2.0)
    sale = _log(client, rep_h, product["sku"], a_customer, 6).json()  # 4 left
    resp = client.patch(f"/api/sales/{sale['id']}", headers=rep_h, json={"quantity": 20})
    assert resp.status_code == 409
    assert db.products.get(product["id"])["stock_qty"] == 4  # unchanged


def test_update_unknown_sale_is_404(client, rep_h):
    assert client.patch("/api/sales/nope", headers=rep_h, json={"quantity": 1}).status_code == 404
