"""Demo / developer helpers. Admin-only.

Not part of the product surface — these exist so a demo can be populated quickly
(e.g. fabricate sales history for a rep who was just added). They mutate the same
in-memory store as everything else and will not exist once Phase 2 moves to a
real database.
"""
from __future__ import annotations

import random
from datetime import date

from fastapi import APIRouter, Depends

from app.deps import require_admin
from app.repositories.memory import MockDB, get_db
from app.schemas import GenerateSalesRequest, GenerateSalesResponse, ProfilePublic
from app.services import profile_service
from app.services.errors import ValidationError
from app.services.mock_data import generate_sales, months_back

router = APIRouter(prefix="/dev", tags=["dev"])


@router.post("/generate-sales", response_model=GenerateSalesResponse)
def generate_sales_history(
    payload: GenerateSalesRequest,
    db: MockDB = Depends(get_db),
    _admin: ProfilePublic = Depends(require_admin),
) -> dict:
    """Fabricate random sales over the last ``months`` for one rep or the whole team."""
    if payload.rep_id:
        rep = db.profiles.get(payload.rep_id)
        if rep is None or rep.get("role") != "rep" or not rep.get("is_active", True):
            raise ValidationError(f"rep_id {payload.rep_id!r} is not an active sales rep")
        rep_ids = [payload.rep_id]
    else:
        rep_ids = [r["id"] for r in profile_service.list_active_reps(db)]
        if not rep_ids:
            raise ValidationError("There are no active reps to generate sales for")

    today = date.today()
    start = months_back(today, payload.months)
    rng = random.Random(payload.seed) if payload.seed is not None else random.Random()

    created = generate_sales(
        db,
        rep_ids=rep_ids,
        start=start,
        end=today,
        rng=rng,
        max_orders_per_day=payload.max_orders_per_day,
        order_seq_start=rng.randint(5000, 9_000_000),
    )
    return {
        "created": created,
        "rep_ids": rep_ids,
        "period": {"date_from": start.isoformat(), "date_to": today.isoformat()},
    }
