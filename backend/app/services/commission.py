"""Sales commission schedule.

One shared, **marginal (progressive)** schedule for every rep, keyed on the rep's
box volume for the *calendar month* of the sale:

    boxes 1-15 in the month    ->  10%
    boxes 16-49 in the month   ->  15%
    boxes 50+  in the month    ->  22%

"Marginal" means each box is paid at its own tier. A rep who starts a month fresh
and logs one 30-box sale earns 15 boxes at 10% and 15 boxes at 15%.

Because the tier depends on running monthly volume, a sale's commission is
**computed live** (see sales_service.commission_amount_for_sale), not frozen on
the row. Only ``unit_price`` is snapshotted at sale time. Changing the numbers
below is the single place to adjust the whole system.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Tier:
    #: cumulative month-to-date box count this tier covers up to (None = no cap)
    up_to: int | None
    #: commission rate applied to revenue for boxes falling in this tier
    rate: float


COMMISSION_TIERS: tuple[Tier, ...] = (
    Tier(up_to=15, rate=0.10),
    Tier(up_to=49, rate=0.15),
    Tier(up_to=None, rate=0.22),
)


def marginal_commission(prior_boxes: int, boxes: int, unit_price: float) -> float:
    """Commission on a sale of ``boxes`` units at ``unit_price`` each, when the
    rep had already sold ``prior_boxes`` this month before it.
    """
    if boxes <= 0 or unit_price <= 0:
        return 0.0

    remaining = boxes
    cursor = max(prior_boxes, 0)
    total = 0.0

    for tier in COMMISSION_TIERS:
        if remaining <= 0:
            break
        capacity = remaining if tier.up_to is None else max(tier.up_to - cursor, 0)
        take = min(remaining, capacity)
        total += take * unit_price * tier.rate
        cursor += take
        remaining -= take

    return round(total + 1e-9, 2)


def describe_tiers() -> list[dict]:
    """Human-readable schedule, handy for the UI and docs."""
    rows: list[dict] = []
    lower = 1
    for tier in COMMISSION_TIERS:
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
