"""Read-side aggregation: the dashboard and the commission report.

Everything here is derived from sales at request time. Each sale is enriched once
via ``sales_service.to_public`` (which computes line total, profit, and the
live marginal commission) and then grouped.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta
from typing import Optional

from app.repositories.base import Record
from app.repositories.memory import MockDB
from app.services import commission_service, sales_service


def _round2(value: float) -> float:
    return round(value + 1e-9, 2)


def _next_month(d: date) -> date:
    return date(d.year + (d.month == 12), (d.month % 12) + 1, 1)


def resolve_period(date_from: Optional[date], date_to: Optional[date]) -> tuple[date, date]:
    """Default to the current calendar month when nothing is supplied."""
    today = date.today()
    if date_from is None and date_to is None:
        return today.replace(day=1), today
    return (date_from or date(1970, 1, 1)), (date_to or today)


def _enriched_sales(db: MockDB, start: date, end: date, rep_id: Optional[str] = None) -> list[Record]:
    rows = db.sales.list_sales(date_from=start, date_to=end, rep_id=rep_id)
    return [sales_service.to_public(db, s) for s in rows]


def build_dashboard(
    db: MockDB,
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
) -> dict:
    start, end = resolve_period(date_from, date_to)
    sales = _enriched_sales(db, start, end)
    adjustments = commission_service.list_adjustments(db, date_from=start, date_to=end)

    revenue = _round2(sum(s["line_total"] for s in sales))
    cost = _round2(sum(s["line_total"] - s["line_profit"] for s in sales))
    adjustment_total = _round2(sum(a["amount"] for a in adjustments))
    commission = _round2(sum(s["commission_amount"] for s in sales) + adjustment_total)
    profit = _round2(revenue - cost)

    # --- revenue-over-time series ---------------------------------------- #
    # One point per day, or per month for windows longer than ~1 year so the
    # payload stays small.
    by_month = (end - start).days > 370
    empty = {"revenue": 0.0, "units": 0, "commission": 0.0}
    buckets: dict[str, dict] = defaultdict(lambda: dict(empty))
    for s in sales:
        key = s["sale_date"][:7] if by_month else s["sale_date"]
        b = buckets[key]
        b["revenue"] += s["line_total"]
        b["units"] += s["quantity"]
        b["commission"] += s["commission_amount"]
    for a in adjustments:
        key = a["effective_date"][:7] if by_month else a["effective_date"]
        buckets[key]["commission"] += a["amount"]

    series: list[dict] = []
    cursor = start.replace(day=1) if by_month else start
    while cursor <= end:
        key = cursor.isoformat()[:7] if by_month else cursor.isoformat()
        b = buckets.get(key, empty)
        series.append(
            {
                "date": key,
                "revenue": _round2(b["revenue"]),
                "units": b["units"],
                "commission": _round2(b["commission"]),
            }
        )
        cursor = _next_month(cursor) if by_month else cursor + timedelta(days=1)

    # --- rep leaderboard: every rep, even with zero activity -------------- #
    adj_by_rep = commission_service.adjustments_by_rep(db, start, end)
    leaderboard: list[dict] = []
    for rep in (p for p in db.profiles.list() if p["role"] == "rep"):
        mine = [s for s in sales if s["rep_id"] == rep["id"]]
        leaderboard.append(
            {
                "rep_id": rep["id"],
                "rep_name": rep["name"],
                "revenue": _round2(sum(s["line_total"] for s in mine)),
                "units": sum(s["quantity"] for s in mine),
                "commission": _round2(
                    sum(s["commission_amount"] for s in mine) + adj_by_rep.get(rep["id"], 0.0)
                ),
                "orders": len({s["order_id"] for s in mine}),
            }
        )
    leaderboard.sort(key=lambda r: (-r["revenue"], r["rep_name"]))

    return {
        "period": {"date_from": start.isoformat(), "date_to": end.isoformat()},
        "totals": {
            "revenue": revenue,
            "cost": cost,
            "profit": profit,
            "commission": commission,
            "units": sum(s["quantity"] for s in sales),
            "orders": len({s["order_id"] for s in sales}),
            "sales_count": len(sales),
        },
        "revenue_series": series,
        "leaderboard": leaderboard,
    }


def commission_report(
    db: MockDB,
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    rep_id: Optional[str] = None,
) -> dict:
    start, end = resolve_period(date_from, date_to)
    sales = _enriched_sales(db, start, end, rep_id=rep_id)
    adj_by_rep = commission_service.adjustments_by_rep(db, start, end, rep_id=rep_id)

    reps = [p for p in db.profiles.list() if p["role"] == "rep"]
    if rep_id:
        reps = [p for p in reps if p["id"] == rep_id]

    def summarize(rep_id_: str, rep_name: str, mine: list[Record], adjustments: float) -> dict:
        revenue = _round2(sum(s["line_total"] for s in mine))
        base = _round2(sum(s["commission_amount"] for s in mine))
        commission = _round2(base + adjustments)
        return {
            "rep_id": rep_id_,
            "rep_name": rep_name,
            "units": sum(s["quantity"] for s in mine),
            "revenue": revenue,
            "base_commission": base,
            "adjustments": _round2(adjustments),
            "commission": commission,
            "sales_count": len(mine),
            "effective_pct": _round2(commission / revenue * 100) if revenue else 0.0,
        }

    rows = [
        summarize(
            rep["id"],
            rep["name"],
            [s for s in sales if s["rep_id"] == rep["id"]],
            adj_by_rep.get(rep["id"], 0.0),
        )
        for rep in reps
    ]
    rows.sort(key=lambda r: (-r["commission"], r["rep_name"]))

    totals = summarize("", "All reps", sales, _round2(sum(adj_by_rep.values())))

    return {
        "period": {"date_from": start.isoformat(), "date_to": end.isoformat()},
        "rows": rows,
        "totals": totals,
    }
