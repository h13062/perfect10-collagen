"""Admin-managed commission configuration.

Two things live here, both edited by an admin and stored in the mock DB:

* **The tier schedule** (``db.commission_tiers``) - one row per tier,
  ``{up_to: int | None, rate: float}``. Replaced wholesale on save so the
  schedule is never briefly invalid. Read back as ``describe_schedule`` (the
  same shape ``/api/commission/tiers`` has always returned).

* **Manual adjustments** (``db.commission_adjustments``) - ad-hoc bonuses (+) or
  deductions (-) applied to a rep for a period. They are added to the tier
  commission in the commission report and the dashboard totals.
"""
from __future__ import annotations

import logging
from datetime import date
from typing import Optional

from app.repositories.base import Record
from app.repositories.memory import MockDB
from app.schemas import (
    CommissionAdjustmentCreate,
    CommissionAdjustmentUpdate,
    CommissionScheduleUpdate,
    ProfilePublic,
)
from app.services.commission import DEFAULT_COMMISSION_TIERS, describe_tiers, tiers_from_rows
from app.services.errors import NotFoundError, ValidationError

logger = logging.getLogger(__name__)


# --------------------------------------------------------------------------- #
# Tier schedule
# --------------------------------------------------------------------------- #
def seed_default_schedule(db: MockDB) -> None:
    """Populate an empty schedule with the built-in default. Called from seed."""
    if db.commission_tiers.list():
        return
    for tier in DEFAULT_COMMISSION_TIERS:
        db.commission_tiers.create({"up_to": tier.up_to, "rate": tier.rate})


def get_schedule_tiers(db: MockDB):
    """Sorted ``Tier`` tuple for the commission math (falls back to the default)."""
    return tiers_from_rows(db.commission_tiers.list())


def describe_schedule(db: MockDB) -> list[dict]:
    """The schedule as ``[{from_box, to_box, rate_pct}, ...]`` for the API/UI."""
    return describe_tiers(get_schedule_tiers(db))


def replace_schedule(db: MockDB, payload: CommissionScheduleUpdate) -> list[dict]:
    """Validate a full schedule and swap it in atomically."""
    caps = [t.to_box for t in payload.tiers if t.to_box is not None]
    open_tiers = [t for t in payload.tiers if t.to_box is None]

    if len(open_tiers) != 1:
        raise ValidationError(
            "The schedule needs exactly one open-ended top tier (a row with no upper box limit)."
        )
    if len(caps) != len(set(caps)):
        raise ValidationError("Tier box limits must all be different.")

    rows = [{"up_to": t.to_box, "rate": round(t.rate_pct / 100, 6)} for t in payload.tiers]

    db.commission_tiers.clear()
    for row in rows:
        db.commission_tiers.create(row)
    logger.info("Commission schedule replaced: %d tiers", len(rows))
    return describe_schedule(db)


def reset_schedule(db: MockDB) -> list[dict]:
    db.commission_tiers.clear()
    seed_default_schedule(db)
    logger.info("Commission schedule reset to default")
    return describe_schedule(db)


# --------------------------------------------------------------------------- #
# Manual adjustments
# --------------------------------------------------------------------------- #
def _rep_or_raise(db: MockDB, rep_id: str) -> Record:
    rep = db.profiles.get(rep_id)
    if rep is None or rep.get("role") != "rep":
        raise ValidationError(f"rep_id {rep_id!r} is not an existing sales rep")
    return rep


def to_public(db: MockDB, row: Record) -> Record:
    rep = db.profiles.get(row["rep_id"]) or {}
    return {**row, "rep_name": rep.get("name", "—")}


def list_adjustments(
    db: MockDB,
    *,
    rep_id: Optional[str] = None,
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
) -> list[Record]:
    rows = db.commission_adjustments.list(rep_id=rep_id)

    def in_range(row: Record) -> bool:
        day = row.get("effective_date", "")
        if date_from and day < date_from.isoformat():
            return False
        if date_to and day > date_to.isoformat():
            return False
        return True

    rows = [r for r in rows if in_range(r)]
    rows.sort(key=lambda r: (r.get("effective_date", ""), r.get("created_at", "")))
    return rows


def adjustments_by_rep(
    db: MockDB, start: date, end: date, rep_id: Optional[str] = None
) -> dict[str, float]:
    """Sum of adjustment amounts per rep over ``[start, end]``."""
    totals: dict[str, float] = {}
    for row in list_adjustments(db, rep_id=rep_id, date_from=start, date_to=end):
        totals[row["rep_id"]] = round(totals.get(row["rep_id"], 0.0) + row["amount"] + 1e-9, 2)
    return totals


def create_adjustment(
    db: MockDB, payload: CommissionAdjustmentCreate, acting_user: ProfilePublic
) -> Record:
    _rep_or_raise(db, payload.rep_id)
    if payload.amount == 0:
        raise ValidationError("Adjustment amount cannot be zero.")
    row = db.commission_adjustments.create(
        {
            "rep_id": payload.rep_id,
            "amount": round(payload.amount + 1e-9, 2),
            "reason": payload.reason.strip(),
            "effective_date": (payload.effective_date or date.today()).isoformat(),
            "created_by": acting_user.id,
        }
    )
    logger.info(
        "Commission adjustment %s: %+.2f for rep %s by %s",
        row["id"], row["amount"], payload.rep_id, acting_user.id,
    )
    return row


def update_adjustment(
    db: MockDB, adjustment_id: str, payload: CommissionAdjustmentUpdate
) -> Record:
    existing = db.commission_adjustments.get(adjustment_id)
    if existing is None:
        raise NotFoundError(f"Adjustment {adjustment_id} not found")

    changes = payload.model_dump(exclude_unset=True)
    if "amount" in changes:
        if changes["amount"] == 0:
            raise ValidationError("Adjustment amount cannot be zero.")
        changes["amount"] = round(changes["amount"] + 1e-9, 2)
    if "reason" in changes and changes["reason"] is not None:
        changes["reason"] = changes["reason"].strip()
    if "effective_date" in changes and changes["effective_date"] is not None:
        changes["effective_date"] = changes["effective_date"].isoformat()

    updated = db.commission_adjustments.update(adjustment_id, changes)
    logger.info("Updated adjustment %s: %s", adjustment_id, sorted(changes))
    return updated


def delete_adjustment(db: MockDB, adjustment_id: str) -> None:
    if db.commission_adjustments.get(adjustment_id) is None:
        raise NotFoundError(f"Adjustment {adjustment_id} not found")
    db.commission_adjustments.delete(adjustment_id)
    logger.info("Deleted adjustment %s", adjustment_id)
