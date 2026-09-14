"""Sales commission schedule (pure math).

One shared, **marginal (progressive)** schedule for every rep, keyed on the rep's
box volume for the *calendar month* of the sale. The default schedule is:

    boxes 1-15 in the month    ->  10%
    boxes 16-49 in the month   ->  15%
    boxes 50+  in the month    ->  22%

"Marginal" means each box is paid at its own tier. A rep who starts a month fresh
and logs one 30-box sale earns 15 boxes at 10% and 15 boxes at 15%.

The schedule is **editable by an admin** and stored row-per-tier in the DB
(``db.commission_tiers``); see ``app/services/commission_service.py``. The default
below is what a fresh store is seeded with and what ``/api/commission/tiers``
falls back to if the schedule is ever emptied. The functions here take an
optional ``tiers`` argument so the pure unit tests can exercise the default.

Because the tier depends on running monthly volume, a sale's commission is
**computed live** (see sales_service.commission_amount_for_sale), not frozen on
the row. Only ``unit_price`` is snapshotted at sale time.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence


@dataclass(frozen=True)
class Tier:
    #: cumulative month-to-date box count this tier covers up to (None = no cap)
    up_to: int | None
    #: commission rate applied to revenue for boxes falling in this tier
    rate: float


DEFAULT_COMMISSION_TIERS: tuple[Tier, ...] = (
    Tier(up_to=15, rate=0.10),
    Tier(up_to=49, rate=0.15),
    Tier(up_to=None, rate=0.22),
)

# Back-compat alias (older imports / docs referred to COMMISSION_TIERS).
COMMISSION_TIERS = DEFAULT_COMMISSION_TIERS


def sort_tiers(tiers: Sequence[Tier]) -> tuple[Tier, ...]:
    """Schedule order: capped tiers ascending by their cap, the uncapped one last."""
    return tuple(
        sorted(tiers, key=lambda t: (t.up_to is None, t.up_to if t.up_to is not None else 0))
    )


def tiers_from_rows(rows: Sequence[dict]) -> tuple[Tier, ...]:
    """Build a sorted tier tuple from stored ``{up_to, rate}`` rows.

    Falls back to the default schedule when there are no rows, so commission math
    never silently collapses to zero if the schedule table is empty.
    """
    if not rows:
        return DEFAULT_COMMISSION_TIERS
    return sort_tiers(Tier(up_to=r["up_to"], rate=r["rate"]) for r in rows)


def marginal_commission(
    prior_boxes: int,
    boxes: int,
    unit_price: float,
    tiers: Sequence[Tier] | None = None,
) -> float:
    """Commission on a sale of ``boxes`` units at ``unit_price`` each, when the
    rep had already sold ``prior_boxes`` this month before it.
    """
    if boxes <= 0 or unit_price <= 0:
        return 0.0

    schedule = DEFAULT_COMMISSION_TIERS if tiers is None else sort_tiers(tiers)

    remaining = boxes
    cursor = max(prior_boxes, 0)
    total = 0.0

    for tier in schedule:
        if remaining <= 0:
            break
        capacity = remaining if tier.up_to is None else max(tier.up_to - cursor, 0)
        take = min(remaining, capacity)
        total += take * unit_price * tier.rate
        cursor += take
        remaining -= take

    return round(total + 1e-9, 2)


def describe_tiers(tiers: Sequence[Tier] | None = None) -> list[dict]:
    """Human-readable schedule, handy for the UI and docs."""
    schedule = DEFAULT_COMMISSION_TIERS if tiers is None else sort_tiers(tiers)
    rows: list[dict] = []
    lower = 1
    for tier in schedule:
        rows.append(
            {
                "from_box": lower,
                "to_box": tier.up_to,
                "rate_pct": round(tier.rate * 100, 2),
            }
        )
        if tier.up_to is not None:
            lower = tier.up_to + 1
    return rows
