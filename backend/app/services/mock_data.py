"""Random sale-history fabrication.

Shared by the startup seed (``app/seed.py``) and the admin-only demo helper
``POST /api/dev/generate-sales``. Generated rows are indistinguishable from a
real logged sale: ``unit_price`` / ``unit_cost`` are snapshotted and stock is
decremented, so every downstream number (revenue, profit, commission) stays
consistent.
"""
from __future__ import annotations

import logging
import random
from calendar import monthrange
from datetime import date, timedelta

from app.repositories.memory import MockDB

logger = logging.getLogger(__name__)

# Seed history spans this many days back from the server's start date, giving
# every rep several calendar months of volume (enough to exercise all tiers).
SEED_HISTORY_DAYS = 120
SEED_RNG_SEED = 42


def months_back(anchor: date, months: int) -> date:
    """The same day-of-month, ``months`` calendar months before ``anchor``."""
    total = anchor.year * 12 + (anchor.month - 1) - months
    year, month = divmod(total, 12)
    month += 1
    return date(year, month, min(anchor.day, monthrange(year, month)[1]))


def generate_sales(
    db: MockDB,
    *,
    rep_ids: list[str],
    start: date,
    end: date,
    rng: random.Random,
    max_orders_per_day: int = 2,
    max_boxes_per_line: int = 8,
    order_seq_start: int = 1000,
) -> int:
    """Create random sales for ``rep_ids`` across ``[start, end]``.

    Returns the number of sale line items created. Products that are inactive or
    out of stock are skipped; a line's quantity is capped at what is on hand.
    """
    customers = db.customers.list_customers()
    active_product_ids = [p["id"] for p in db.products.list() if p.get("is_active")]
    if not customers or not active_product_ids or not rep_ids:
        return 0
    customer_ids = [c["id"] for c in customers]

    created = 0
    order_seq = order_seq_start
    day = start
    while day <= end:
        for _ in range(rng.randint(0, max_orders_per_day)):
            order_seq += 1
            order_id = f"SO-{order_seq}"
            rep_id = rng.choice(rep_ids)
            customer_id = rng.choice(customer_ids)
            for _ in range(rng.randint(1, 2)):
                product_id = rng.choice(active_product_ids)
                live = db.products.get(product_id)
                if live is None or live["stock_qty"] <= 0:
                    continue
                quantity = min(rng.randint(1, max_boxes_per_line), live["stock_qty"])
                db.sales.create(
                    {
                        "order_id": order_id,
                        "product_id": product_id,
                        "customer_id": customer_id,
                        "rep_id": rep_id,
                        "sale_date": day.isoformat(),
                        "quantity": quantity,
                        "unit_price": live["wholesale_price"],  # snapshot — reps sell at wholesale
                        "unit_cost": live["cost_price"],  # snapshot
                    }
                )
                db.products.update(product_id, {"stock_qty": live["stock_qty"] - quantity})
                created += 1
        day += timedelta(days=1)
    return created
