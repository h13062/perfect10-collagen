"""Product / inventory business rules."""
from __future__ import annotations

import logging
from typing import Optional

from app.repositories.base import Record
from app.repositories.memory import MockDB
from app.schemas import ProductCreate, ProductUpdate
from app.services.errors import ConflictError, NotFoundError

logger = logging.getLogger(__name__)


def is_low_stock(product: Record) -> bool:
    return product.get("stock_qty", 0) <= product.get("low_stock_threshold", 0)


def to_public(product: Record) -> Record:
    """Add the computed ``is_low_stock`` flag for API responses."""
    return {**product, "is_low_stock": is_low_stock(product)}


def _sku_taken(db: MockDB, sku: str, *, exclude_id: Optional[str] = None) -> bool:
    target = sku.strip().lower()
    for row in db.products.list():
        if row["id"] == exclude_id:
            continue
        if row.get("sku", "").strip().lower() == target:
            return True
    return False


def list_products(
    db: MockDB,
    *,
    include_inactive: bool = False,
    low_stock_only: bool = False,
    search: Optional[str] = None,
) -> list[Record]:
    rows = db.products.list()
    if not include_inactive:
        rows = [r for r in rows if r.get("is_active", True)]
    if low_stock_only:
        rows = [r for r in rows if is_low_stock(r)]
    if search:
        needle = search.strip().lower()
        rows = [
            r
            for r in rows
            if needle in r.get("name", "").lower() or needle in r.get("sku", "").lower()
        ]
    rows.sort(key=lambda r: r.get("sku", ""))
    return rows


def list_low_stock(db: MockDB) -> list[Record]:
    return db.products.list_low_stock()


def get_product(db: MockDB, identifier: str) -> Record:
    """Look up by id, then by SKU."""
    row = db.products.find_by_identifier(identifier)
    if row is None:
        raise NotFoundError(f"Product {identifier} not found")
    return row


def create_product(db: MockDB, payload: ProductCreate) -> Record:
    if _sku_taken(db, payload.sku):
        raise ConflictError(f"SKU {payload.sku!r} is already in use")
    data = payload.model_dump()
    data["is_active"] = True
    created = db.products.create(data)
    logger.info("Created product %s (%s)", created["id"], created["sku"])
    return created


def update_product(db: MockDB, product_id: str, payload: ProductUpdate) -> Record:
    if db.products.get(product_id) is None:
        raise NotFoundError(f"Product {product_id} not found")
    changes = payload.model_dump(exclude_unset=True)
    if "sku" in changes and _sku_taken(db, changes["sku"], exclude_id=product_id):
        raise ConflictError(f"SKU {changes['sku']!r} is already in use")
    updated = db.products.update(product_id, changes)
    logger.info("Updated product %s: %s", product_id, sorted(changes))
    return updated


def restock_product(db: MockDB, product_id: str, quantity: int) -> Record:
    product = db.products.get(product_id)
    if product is None:
        raise NotFoundError(f"Product {product_id} not found")
    new_qty = product.get("stock_qty", 0) + quantity
    updated = db.products.update(product_id, {"stock_qty": new_qty})
    logger.info("Restocked product %s by %d -> %d", product_id, quantity, new_qty)
    return updated


def deactivate_product(db: MockDB, product_id: str) -> None:
    """Soft-delete: keep the row so sales history stays valid."""
    if db.products.get(product_id) is None:
        raise NotFoundError(f"Product {product_id} not found")
    db.products.update(product_id, {"is_active": False})
    logger.info("Deactivated product %s", product_id)
