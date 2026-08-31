"""Seed the in-memory store with realistic demo data on startup.

Deterministic: a fixed RNG seed and dates anchored to the day the server starts,
so the dashboard always shows a few weeks of recent activity.
"""
from __future__ import annotations

import logging
import random
from datetime import date, timedelta

from app.config import get_settings
from app.repositories.memory import MockDB
from app.security import hash_password

logger = logging.getLogger(__name__)

# Fixed ids keep cross-entity references stable and debuggable.
ADMIN_ID = "00000000-0000-0000-0000-0000000000a1"
REP_DANA = "00000000-0000-0000-0000-0000000000r1"
REP_MILES = "00000000-0000-0000-0000-0000000000r2"
REP_PRIYA = "00000000-0000-0000-0000-0000000000r3"

REP_PASSWORD = "rep1234"  # documented in README; same for all seeded reps


def _seed_profiles(db: MockDB) -> None:
    settings = get_settings()
    # profile.commission_pct is kept for data-model / Phase 2 parity but is no
    # longer used for pay: commission follows the shared tier schedule in
    # app/services/commission.py. Seeded as 0.0 to avoid implying otherwise.
    profiles = [
        {
            "id": ADMIN_ID,
            "role": "admin",
            "name": "Avery Admin",
            "email": settings.seed_admin_email,
            "commission_pct": 0.0,
            "is_active": True,
            "password_hash": hash_password(settings.seed_admin_password),
        },
        {
            "id": REP_DANA,
            "role": "rep",
            "name": "Dana Cruz",
            "email": "dana@collagencrm.com",
            "commission_pct": 0.0,
            "is_active": True,
            "password_hash": hash_password(REP_PASSWORD),
        },
        {
            "id": REP_MILES,
            "role": "rep",
            "name": "Miles Okafor",
            "email": "miles@collagencrm.com",
            "commission_pct": 0.0,
            "is_active": True,
            "password_hash": hash_password(REP_PASSWORD),
        },
        {
            "id": REP_PRIYA,
            "role": "rep",
            "name": "Priya Nair",
            "email": "priya@collagencrm.com",
            "commission_pct": 0.0,
            "is_active": True,
            "password_hash": hash_password(REP_PASSWORD),
        },
    ]
    for row in profiles:
        db.profiles.create(row)


def _seed_customers(db: MockDB) -> list[str]:
    reps = [REP_DANA, REP_MILES, REP_PRIYA, None]
    names = [
        ("Bright Wellness Spa", "orders@brightwellness.com", "+1-206-555-0111"),
        ("Coastal Nutrition Co", "buyer@coastalnutri.com", "+1-206-555-0122"),
        ("Evergreen Pharmacy", "purchasing@evergreenrx.com", "+1-425-555-0133"),
        ("Harbor Fitness Club", "frontdesk@harborfit.com", "+1-253-555-0144"),
        ("Lotus Beauty Bar", "hello@lotusbeauty.com", "+1-206-555-0155"),
        ("Meridian Health Foods", "wholesale@meridianhf.com", "+1-360-555-0166"),
        ("Northgate Med Clinic", "supplies@northgatemed.com", "+1-206-555-0177"),
        ("Puget Sound Yoga", "studio@psyoga.com", "+1-206-555-0188"),
        ("Rainier Supplements", "team@rainiersupp.com", "+1-425-555-0199"),
        ("Summit Sports Rehab", "clinic@summitrehab.com", "+1-253-555-0200"),
        ("Willow Day Spa", "book@willowdayspa.com", "+1-360-555-0211"),
    ]
    ids: list[str] = []
    for idx, (name, email, phone) in enumerate(names):
        created = db.customers.create(
            {
                "name": name,
                "email": email,
                "phone": phone,
                "assigned_rep_id": reps[idx % len(reps)],
                "notes": "",
                "is_active": True,
            }
        )
        ids.append(created["id"])
    return ids


# Perfect 10 Marine Collagen (by Dr Dumore) — a ready-to-drink marine collagen
# line. One SKU per flavor; sold as a BOX of 30 single-serve 50 ml pouches
# (10 g hydrolyzed Type I marine collagen + bird's nest + multivitamin / pouch).
#
# Pricing per box: retail (storefront) $150, wholesale (rep -> account) $105,
# landed cost $45. Reps sell at wholesale, so a sale's unit_price snapshots the
# wholesale price and commission/revenue run on that. `quantity` = boxes.
#
# Flavors confirmed on the storefront: California Peach, Alishan Lychee,
# Matcha Latte. The rest are placeholders in the same style — replace with the
# real names once known.
_MARINE_COLLAGEN_FLAVORS = [
    ("PEACH", "California Peach", 420),      # confirmed
    ("LYCHEE", "Alishan Lychee", 380),       # confirmed
    ("MATCHA", "Matcha Latte", 95),          # confirmed
    ("YUZU", "Yuzu Honey", 320),             # placeholder
    ("MANGO", "Mango Pomelo", 260),          # placeholder
    ("OSMANTHUS", "Osmanthus Oolong", 160),  # placeholder
    ("PANDAN", "Coconut Pandan", 40),        # placeholder — seeded low for the demo
    ("ROSELLE", "Roselle Hibiscus", 210),    # placeholder
]

# lumiPEARL — marine collagen + cultured pearl extract. "Coming soon" on the
# storefront, so seeded inactive with no stock.
_LUMIPEARL_FLAVORS = [
    ("PEACH", "California Peach"),
    ("MATCHA", "Matcha Latte"),
]


def _seed_products(db: MockDB) -> list[dict]:
    created: list[dict] = []
    for code, flavor, stock in _MARINE_COLLAGEN_FLAVORS:
        created.append(
            db.products.create(
                {
                    "sku": f"P10-MC-{code}",
                    "name": f"Perfect 10 Marine Collagen — {flavor}",
                    "cost_price": 45.00,
                    "wholesale_price": 105.00,
                    "retail_price": 150.00,
                    "stock_qty": stock,
                    "low_stock_threshold": 48,
                    "is_active": True,
                }
            )
        )
    for code, flavor in _LUMIPEARL_FLAVORS:
        created.append(
            db.products.create(
                {
                    "sku": f"P10-LP-{code}",
                    "name": f"Perfect 10 lumiPEARL — {flavor}",
                    "cost_price": 54.00,
                    "wholesale_price": 118.00,
                    "retail_price": 168.00,
                    "stock_qty": 0,
                    "low_stock_threshold": 48,
                    "is_active": False,  # not launched yet
                }
            )
        )
    return created


def _seed_sales(db: MockDB, customer_ids: list[str], products: list[dict]) -> None:
    rng = random.Random(42)
    today = date.today()
    rep_ids = [REP_DANA, REP_MILES, REP_PRIYA]
    sellable = [p for p in products if p.get("is_active")]

    order_seq = 1000
    for day_offset in range(21, 0, -1):
        sale_day = today - timedelta(days=day_offset)
        # 0-3 orders per day
        for _ in range(rng.randint(0, 3)):
            order_seq += 1
            order_id = f"SO-{order_seq}"
            rep_id = rng.choice(rep_ids)
            customer_id = rng.choice(customer_ids)
            # 1-2 line items per order
            for _ in range(rng.randint(1, 2)):
                product = rng.choice(sellable)
                live = db.products.get(product["id"])
                if live is None or live["stock_qty"] <= 0:
                    continue
                quantity = min(rng.randint(1, 6), live["stock_qty"])
                db.sales.create(
                    {
                        "order_id": order_id,
                        "product_id": product["id"],
                        "customer_id": customer_id,
                        "rep_id": rep_id,
                        "sale_date": sale_day.isoformat(),
                        "quantity": quantity,
                        "unit_price": product["wholesale_price"],  # wholesale snapshot
                        "unit_cost": product["cost_price"],  # snapshot
                    }
                )
                db.products.update(product["id"], {"stock_qty": live["stock_qty"] - quantity})


def seed_database(db: MockDB, *, reset: bool = True) -> MockDB:
    """(Re)populate the store. Idempotent when reset=True."""
    if reset:
        db.reset()
    if db.profiles.list():
        logger.info("Seed skipped: store already populated")
        return db

    _seed_profiles(db)
    customer_ids = _seed_customers(db)
    products = _seed_products(db)
    _seed_sales(db, customer_ids, products)
    logger.info(
        "Seeded store: %d profiles, %d customers, %d products, %d sale line items",
        len(db.profiles.list()),
        len(db.customers.list()),
        len(db.products.list()),
        len(db.sales.list()),
    )
    return db
