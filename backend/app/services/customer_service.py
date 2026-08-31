"""Customer business rules."""
from __future__ import annotations

import logging
from typing import Optional

from app.repositories.base import Record
from app.repositories.memory import MockDB
from app.schemas import CustomerCreate, CustomerUpdate
from app.services.errors import NotFoundError, ValidationError

logger = logging.getLogger(__name__)


def _require_valid_rep(db: MockDB, rep_id: Optional[str]) -> None:
    if rep_id is None:
        return
    profile = db.profiles.get(rep_id)
    if profile is None or profile.get("role") != "rep":
        raise ValidationError(f"assigned_rep_id {rep_id!r} is not an existing sales rep")


def list_customers(
    db: MockDB,
    *,
    assigned_rep_id: Optional[str] = None,
    include_inactive: bool = False,
    search: Optional[str] = None,
) -> list[Record]:
    return db.customers.list_customers(
        assigned_rep_id=assigned_rep_id,
        include_inactive=include_inactive,
        search=search,
    )


def get_customer(db: MockDB, customer_id: str) -> Record:
    row = db.customers.get(customer_id)
    if row is None:
        raise NotFoundError(f"Customer {customer_id} not found")
    return row


def create_customer(db: MockDB, payload: CustomerCreate) -> Record:
    _require_valid_rep(db, payload.assigned_rep_id)
    data = payload.model_dump()
    data["is_active"] = True
    created = db.customers.create(data)
    logger.info("Created customer %s (%s)", created["id"], created["name"])
    return created


def update_customer(db: MockDB, customer_id: str, payload: CustomerUpdate) -> Record:
    if db.customers.get(customer_id) is None:
        raise NotFoundError(f"Customer {customer_id} not found")
    changes = payload.model_dump(exclude_unset=True)
    if "assigned_rep_id" in changes:
        _require_valid_rep(db, changes["assigned_rep_id"])
    updated = db.customers.update(customer_id, changes)
    logger.info("Updated customer %s: %s", customer_id, sorted(changes))
    return updated


def deactivate_customer(db: MockDB, customer_id: str) -> None:
    """Soft-delete: keep the row so sales history stays valid."""
    if db.customers.get(customer_id) is None:
        raise NotFoundError(f"Customer {customer_id} not found")
    db.customers.update(customer_id, {"is_active": False})
    logger.info("Deactivated customer %s", customer_id)
