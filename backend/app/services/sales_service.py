"""Sales + commission business rules.

Key invariants (from the project brief + the agreed commission model):
- ``unit_price`` is snapshotted at sale time and never changes afterwards, even
  if the product price changes.
- Commission is **not** stored on the row. It follows one shared marginal
  schedule (app/services/commission.py) keyed on the rep's box volume for the
  calendar month, so it is computed live on read.
- Logging a sale decrements the product's ``stock_qty`` and is rejected if there
  is not enough stock.
"""
from __future__ import annotations

import logging
from datetime import date
from typing import Optional
from uuid import uuid4

from app.repositories.base import Record
from app.repositories.memory import MockDB
from app.schemas import ProfilePublic, SaleCreate, SaleUpdate
from app.services.commission import marginal_commission, tiers_from_rows
from app.services.errors import ConflictError, ForbiddenError, NotFoundError, ValidationError

logger = logging.getLogger(__name__)

# ordering used to walk a rep's month: sale day, then log order, then id
_ORDER_KEY = lambda s: (s.get("sale_date", ""), s.get("created_at", ""), s.get("id", ""))  # noqa: E731


def _round2(value: float) -> float:
    return round(value + 1e-9, 2)


def line_total(sale: Record) -> float:
    return _round2(sale["unit_price"] * sale["quantity"])


def line_cost(sale: Record) -> float:
    return _round2(sale.get("unit_cost", 0.0) * sale["quantity"])


def line_profit(sale: Record) -> float:
    return _round2(line_total(sale) - line_cost(sale))


def _month_key(iso_date: str) -> str:
    return iso_date[:7]  # 'YYYY-MM'


def prior_boxes_this_month(db: MockDB, sale: Record) -> int:
    """Boxes the rep sold in this sale's calendar month, before this sale."""
    month = _month_key(sale["sale_date"])
    siblings = [
        s
        for s in db.sales.list()
        if s["rep_id"] == sale["rep_id"] and _month_key(s["sale_date"]) == month
    ]
    siblings.sort(key=_ORDER_KEY)
    prior = 0
    for s in siblings:
        if s["id"] == sale["id"]:
            break
        prior += s["quantity"]
    return prior


def commission_amount_for_sale(db: MockDB, sale: Record) -> float:
    prior = prior_boxes_this_month(db, sale)
    tiers = tiers_from_rows(db.commission_tiers.list())
    return marginal_commission(prior, sale["quantity"], sale["unit_price"], tiers)


def to_public(db: MockDB, sale: Record) -> Record:
    total = line_total(sale)
    commission = commission_amount_for_sale(db, sale)
    return {
        **sale,
        "unit_cost": sale.get("unit_cost", 0.0),
        "line_total": total,
        "line_profit": line_profit(sale),
        "commission_amount": commission,
        # effective blended rate for this sale, for display
        "commission_pct": _round2(commission / total * 100) if total else 0.0,
    }


def to_detail(db: MockDB, sale: Record) -> Record:
    product = db.products.get(sale["product_id"]) or {}
    customer = db.customers.get(sale["customer_id"]) or {}
    rep = db.profiles.get(sale["rep_id"]) or {}
    return {
        **to_public(db, sale),
        "product_name": product.get("name", "—"),
        "product_sku": product.get("sku", "—"),
        "customer_name": customer.get("name", "—"),
        "rep_name": rep.get("name", "—"),
    }


def _resolve_rep_id(db: MockDB, payload_rep_id: Optional[str], acting_user: ProfilePublic) -> str:
    if acting_user.role == "rep":
        # A rep logs sales under their own name. Scanning someone else's QR (or
        # any other attempt to name a different rep_id) is a misattribution
        # attempt and is rejected outright, not silently corrected - the role
        # check is the security boundary, not the UI that hides the field.
        if payload_rep_id and payload_rep_id != acting_user.id:
            raise ForbiddenError("This sale would credit another rep - ask an admin to log it.")
        return acting_user.id
    if not payload_rep_id:
        raise ValidationError("rep_id is required when logging a sale as an admin")
    rep = db.profiles.get(payload_rep_id)
    if rep is None or rep.get("role") != "rep":
        raise ValidationError(f"rep_id {payload_rep_id!r} is not an existing sales rep")
    if not rep.get("is_active", True):
        raise ValidationError(f"Rep {rep['name']} is deactivated")
    return payload_rep_id


def log_sale(db: MockDB, payload: SaleCreate, acting_user: ProfilePublic) -> Record:
    product = db.products.find_by_identifier(payload.product_id)
    if product is None:
        raise NotFoundError(f"Product {payload.product_id!r} not found")
    if not product.get("is_active", True):
        raise ValidationError(f"Product {product['sku']} is inactive and cannot be sold")

    customer = db.customers.get(payload.customer_id)
    if customer is None:
        raise NotFoundError(f"Customer {payload.customer_id!r} not found")
    if not customer.get("is_active", True):
        raise ValidationError("Customer is inactive and cannot be assigned new sales")

    rep_id = _resolve_rep_id(db, payload.rep_id, acting_user)
    rep = db.profiles.get(rep_id)

    if product["stock_qty"] < payload.quantity:
        raise ConflictError(
            f"Not enough stock for {product['sku']}: "
            f"{product['stock_qty']} on hand, {payload.quantity} requested"
        )

    sale = db.sales.create(
        {
            "order_id": payload.order_id or f"SO-{uuid4().hex[:8].upper()}",
            "product_id": product["id"],
            "customer_id": customer["id"],
            "rep_id": rep_id,
            "sale_date": (payload.sale_date or date.today()).isoformat(),
            "quantity": payload.quantity,
            "unit_price": product["wholesale_price"],  # snapshot — reps sell at wholesale
            "unit_cost": product["cost_price"],  # snapshot
        }
    )
    db.products.update(product["id"], {"stock_qty": product["stock_qty"] - payload.quantity})
    logger.info(
        "Logged sale %s: %d x %s to %s by %s",
        sale["id"], payload.quantity, product["sku"], customer["name"], rep.get("name"),
    )
    return sale


def list_sales(
    db: MockDB,
    *,
    rep_id: Optional[str] = None,
    customer_id: Optional[str] = None,
    product_id: Optional[str] = None,
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
) -> list[Record]:
    return db.sales.list_sales(
        rep_id=rep_id,
        customer_id=customer_id,
        product_id=product_id,
        date_from=date_from,
        date_to=date_to,
    )


def get_sale(db: MockDB, sale_id: str) -> Record:
    sale = db.sales.get(sale_id)
    if sale is None:
        raise NotFoundError(f"Sale {sale_id} not found")
    return sale


def update_sale(db: MockDB, sale_id: str, payload: SaleUpdate) -> Record:
    """Correct a mis-logged sale. Adjusts stock if the quantity changes."""
    sale = db.sales.get(sale_id)
    if sale is None:
        raise NotFoundError(f"Sale {sale_id} not found")

    changes = payload.model_dump(exclude_unset=True)

    if "customer_id" in changes:
        customer = db.customers.get(changes["customer_id"])
        if customer is None:
            raise NotFoundError(f"Customer {changes['customer_id']!r} not found")

    if "sale_date" in changes and changes["sale_date"] is not None:
        changes["sale_date"] = changes["sale_date"].isoformat()

    if "quantity" in changes and changes["quantity"] != sale["quantity"]:
        product = db.products.get(sale["product_id"])
        delta = changes["quantity"] - sale["quantity"]  # >0 means we need more stock
        if product is not None:
            if delta > 0 and product["stock_qty"] < delta:
                raise ConflictError(
                    f"Not enough stock to increase this sale by {delta} "
                    f"({product['stock_qty']} on hand)"
                )
            db.products.update(product["id"], {"stock_qty": product["stock_qty"] - delta})

    updated = db.sales.update(sale_id, changes)
    logger.info("Updated sale %s: %s", sale_id, sorted(changes))
    return updated


def delete_sale(db: MockDB, sale_id: str) -> None:
    """Hard-delete and return the units to stock."""
    sale = db.sales.get(sale_id)
    if sale is None:
        raise NotFoundError(f"Sale {sale_id} not found")
    product = db.products.get(sale["product_id"])
    if product is not None:
        db.products.update(product["id"], {"stock_qty": product["stock_qty"] + sale["quantity"]})
    db.sales.delete(sale_id)
    logger.info("Deleted sale %s, restored %d to stock", sale_id, sale["quantity"])
