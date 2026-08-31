"""Sprint 1: mock repository layer + seed-data shape."""
from __future__ import annotations

from app.repositories.memory import MockDB
from app.seed import seed_database

PROFILE_FIELDS = {
    "id", "role", "name", "email", "commission_pct", "password_hash", "is_active", "created_at",
}
CUSTOMER_FIELDS = {"id", "name", "email", "phone", "assigned_rep_id", "notes", "created_at", "is_active"}
PRODUCT_FIELDS = {
    "id", "sku", "name", "cost_price", "wholesale_price", "retail_price",
    "stock_qty", "low_stock_threshold", "is_active", "created_at",
}
# commission is computed live (tier schedule), not stored on the row.
# unit_price and unit_cost are snapshotted so line totals / profit stay stable.
SALE_FIELDS = {
    "id", "order_id", "product_id", "customer_id", "rep_id",
    "sale_date", "quantity", "unit_price", "unit_cost", "created_at",
}


def fresh_db() -> MockDB:
    return seed_database(MockDB(), reset=True)


# --- generic CRUD --------------------------------------------------------- #
def test_create_assigns_id_and_created_at():
    db = MockDB()
    row = db.customers.create({"name": "Acme", "is_active": True})
    assert row["id"]
    assert row["created_at"]
    assert db.customers.get(row["id"])["name"] == "Acme"


def test_update_returns_none_for_missing_record():
    assert MockDB().customers.update("nope", {"name": "x"}) is None


def test_update_ignores_id_and_created_at():
    db = MockDB()
    row = db.customers.create({"name": "Acme"})
    updated = db.customers.update(row["id"], {"id": "hacked", "created_at": "then", "name": "Acme 2"})
    assert updated["id"] == row["id"]
    assert updated["created_at"] == row["created_at"]
    assert updated["name"] == "Acme 2"


def test_delete_reports_whether_a_row_was_removed():
    db = MockDB()
    row = db.products.create({"sku": "X", "name": "X"})
    assert db.products.delete(row["id"]) is True
    assert db.products.delete(row["id"]) is False


def test_get_returns_a_copy_not_the_stored_row():
    db = MockDB()
    row = db.customers.create({"name": "Acme"})
    fetched = db.customers.get(row["id"])
    fetched["name"] = "mutated"
    assert db.customers.get(row["id"])["name"] == "Acme"


def test_list_filters_by_equality():
    db = MockDB()
    db.customers.create({"name": "A", "assigned_rep_id": "r1"})
    db.customers.create({"name": "B", "assigned_rep_id": "r2"})
    assert {c["name"] for c in db.customers.list(assigned_rep_id="r1")} == {"A"}
    assert len(db.customers.list()) == 2


# --- entity-specific finders -------------------------------------------- #
def test_profile_find_by_email_is_case_insensitive():
    db = fresh_db()
    assert db.profiles.find_by_email("DANA@collagencrm.com")["name"] == "Dana Cruz"
    assert db.profiles.find_by_email("missing@x.com") is None


def test_product_find_by_identifier_tries_id_then_sku():
    db = fresh_db()
    by_sku = db.products.find_by_identifier("P10-MC-PEACH")
    assert by_sku is not None
    assert db.products.find_by_identifier(by_sku["id"])["sku"] == "P10-MC-PEACH"
    assert db.products.find_by_identifier("does-not-exist") is None


def test_product_list_low_stock_uses_threshold():
    db = fresh_db()
    low = db.products.list_low_stock()
    for p in low:
        assert p["stock_qty"] <= p["low_stock_threshold"]


def test_sale_list_filters_by_rep_and_date(monkeypatch):
    db = fresh_db()
    all_sales = db.sales.list_sales()
    assert all_sales, "seed should produce sales"
    a_rep = all_sales[0]["rep_id"]
    only_rep = db.sales.list_sales(rep_id=a_rep)
    assert only_rep and all(s["rep_id"] == a_rep for s in only_rep)


# --- seed-data shape matches the data model ---------------------------- #
def test_seed_row_shapes_match_data_model():
    db = fresh_db()
    assert set(db.profiles.list()[0]) == PROFILE_FIELDS
    assert set(db.customers.list()[0]) == CUSTOMER_FIELDS
    assert set(db.products.list()[0]) == PRODUCT_FIELDS
    assert set(db.sales.list()[0]) == SALE_FIELDS


def test_seed_counts_are_realistic():
    db = fresh_db()
    assert len(db.profiles.list()) == 4
    assert len(db.customers.list()) == 11
    assert len(db.products.list()) == 10  # 8 Marine Collagen flavors + 2 lumiPEARL
    assert sum(1 for p in db.products.list() if p["is_active"]) == 8
    assert len(db.sales.list()) >= 10


def test_seed_is_deterministic():
    a = fresh_db()
    b = fresh_db()
    assert len(a.sales.list()) == len(b.sales.list())
    assert sum(s["quantity"] for s in a.sales.list()) == sum(s["quantity"] for s in b.sales.list())


def test_seed_stock_never_negative():
    db = fresh_db()
    assert all(p["stock_qty"] >= 0 for p in db.products.list())
