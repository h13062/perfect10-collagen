"""In-memory implementation of the repository layer (Sprints 1-5).

Backed by ordinary dicts. Data lives only for the lifetime of the process and is
re-seeded on startup - that is expected and fine for this phase.
"""
from __future__ import annotations

import copy
import logging
from datetime import date, datetime, timezone
from typing import Any, Optional
from uuid import uuid4

from app.repositories.base import Record, Repository

logger = logging.getLogger(__name__)


def _utcnow_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class InMemoryRepository(Repository):
    """Generic dict-backed CRUD store. One instance holds one entity's rows."""

    #: fields that receive a server-generated default on create
    def __init__(self) -> None:
        self._rows: dict[str, Record] = {}

    # -- helpers ---------------------------------------------------------- #
    def clear(self) -> None:
        self._rows.clear()

    def _match(self, row: Record, filters: dict[str, Any]) -> bool:
        for key, value in filters.items():
            if value is None:
                continue
            if row.get(key) != value:
                return False
        return True

    # -- Repository contract -------------------------------------------- #
    def list(self, **filters: Any) -> list[Record]:
        return [copy.deepcopy(r) for r in self._rows.values() if self._match(r, filters)]

    def get(self, record_id: str) -> Optional[Record]:
        row = self._rows.get(record_id)
        return copy.deepcopy(row) if row is not None else None

    def create(self, data: Record) -> Record:
        row = copy.deepcopy(data)
        row.setdefault("id", str(uuid4()))
        row.setdefault("created_at", _utcnow_iso())
        if row["id"] in self._rows:
            raise ValueError(f"duplicate id: {row['id']}")
        self._rows[row["id"]] = row
        return copy.deepcopy(row)

    def update(self, record_id: str, changes: Record) -> Optional[Record]:
        row = self._rows.get(record_id)
        if row is None:
            return None
        for key, value in changes.items():
            if key in ("id", "created_at"):
                continue
            row[key] = value
        return copy.deepcopy(row)

    def delete(self, record_id: str) -> bool:
        return self._rows.pop(record_id, None) is not None


class ProfileRepository(InMemoryRepository):
    def find_by_email(self, email: str) -> Optional[Record]:
        target = (email or "").strip().lower()
        for row in self._rows.values():
            if row.get("email", "").strip().lower() == target:
                return copy.deepcopy(row)
        return None


class CustomerRepository(InMemoryRepository):
    def list_customers(
        self,
        *,
        assigned_rep_id: Optional[str] = None,
        include_inactive: bool = False,
        search: Optional[str] = None,
    ) -> list[Record]:
        rows = self.list(assigned_rep_id=assigned_rep_id)
        if not include_inactive:
            rows = [r for r in rows if r.get("is_active", True)]
        if search:
            needle = search.strip().lower()
            rows = [
                r
                for r in rows
                if needle in (r.get("name") or "").lower()
                or needle in (r.get("email") or "").lower()
            ]
        return rows


class ProductRepository(InMemoryRepository):
    def find_by_identifier(self, identifier: str) -> Optional[Record]:
        """Try id first, then fall back to SKU (case-insensitive)."""
        row = self.get(identifier)
        if row is not None:
            return row
        target = (identifier or "").strip().lower()
        for candidate in self._rows.values():
            if candidate.get("sku", "").strip().lower() == target:
                return copy.deepcopy(candidate)
        return None

    def list_low_stock(self, *, include_inactive: bool = False) -> list[Record]:
        rows = self.list()
        if not include_inactive:
            rows = [r for r in rows if r.get("is_active", True)]
        return [r for r in rows if r.get("stock_qty", 0) <= r.get("low_stock_threshold", 0)]


class SaleRepository(InMemoryRepository):
    def list_sales(
        self,
        *,
        rep_id: Optional[str] = None,
        customer_id: Optional[str] = None,
        product_id: Optional[str] = None,
        date_from: Optional[date] = None,
        date_to: Optional[date] = None,
    ) -> list[Record]:
        rows = self.list(rep_id=rep_id, customer_id=customer_id, product_id=product_id)

        def in_range(row: Record) -> bool:
            try:
                sale_day = date.fromisoformat(row["sale_date"])
            except (KeyError, ValueError) as exc:
                logger.warning("Sale %s has unparseable sale_date: %s", row.get("id"), exc)
                return False
            if date_from and sale_day < date_from:
                return False
            if date_to and sale_day > date_to:
                return False
            return True

        rows = [r for r in rows if in_range(r)]
        rows.sort(key=lambda r: (r.get("sale_date", ""), r.get("created_at", "")))
        return rows


class MockDB:
    """Aggregate holder for every repository - the single seam the app depends on."""

    def __init__(self) -> None:
        self.profiles = ProfileRepository()
        self.customers = CustomerRepository()
        self.products = ProductRepository()
        self.sales = SaleRepository()
        # Admin-managed commission config: one row per tier, one row per adjustment.
        self.commission_tiers = InMemoryRepository()
        self.commission_adjustments = InMemoryRepository()

    def reset(self) -> None:
        self.profiles.clear()
        self.customers.clear()
        self.products.clear()
        self.sales.clear()
        self.commission_tiers.clear()
        self.commission_adjustments.clear()


_db = MockDB()


def get_db() -> MockDB:
    """FastAPI dependency + import target. Always returns the process-wide store."""
    return _db
