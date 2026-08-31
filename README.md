# Collagen Sales CRM

A small, standalone full-stack CRM for the **Perfect 10 Marine Collagen** line
(by Dr Dumore): a commission-paid sales team, a customer list, product /
inventory, sales history, and a dashboard.

The product is a ready-to-drink marine collagen sold as a **box of 30
single-serve pouches**, in eight flavors, with a second formula (**lumiPEARL**,
marine collagen + pearl extract) not yet launched. A sale's `quantity` is a
count of **boxes** — the unit the commission tiers count.

**Pricing is three-tier**: `cost_price` (landed cost), `wholesale_price` (what a
rep sells to an account at), and `retail_price` (storefront / MSRP). Marine
Collagen is $45 / $105 / $150 per box. **A sale books at the wholesale price** —
that is what `unit_price` snapshots, and what revenue, profit, and commission are
computed from.

This project is **self-contained** — it does not read from or write to any other
codebase or database. (The storefront theme at `../perfect10-theme` was used only
as a reference for the product catalog and visual identity.)

## Tech stack

| Layer    | Choice                                             |
| -------- | ------------------------------------------------- |
| Frontend | React 19 + TypeScript + Vite + Tailwind CSS v4     |
| Backend  | FastAPI (Python 3.14)                              |
| Data     | In-memory mock repository layer (Sprints 1–5)      |
| Auth     | Email/password → JWT (HS256), roles `admin`/`rep`  |
| Tests    | pytest                                             |

> **Phase 2 (later):** the mock repositories get swapped for Supabase-backed
> implementations behind the same interface, and auth moves to Supabase Auth.
> Not started yet.

## Repo layout

```
backend/          FastAPI app
  app/
    repositories/  repository interface + in-memory implementation
    services/      business logic (route handlers stay thin)
    routers/       HTTP endpoints
    seed.py        demo data, loaded on startup
  tests/           pytest suite (run at the end of every sprint)
frontend/         Vite + React + TS + Tailwind
docs/
  bug-log.md       running log of real bugs found and fixed
```

## Running it

You need **two terminals** — one for the API, one for the web app. No database,
no Docker: the backend seeds itself in memory on every start.

**Prerequisites:** Python 3.12+ and Node 20+ (developed on Python 3.14 / Node 25).

> **Shortcut (Windows):** after the one-time setup below, run `.\run-dev.ps1`
> from the repo root — it opens both servers in separate windows.

### 1. Backend API → http://localhost:8000

First time only — create the virtualenv and install dependencies:

```powershell
# from the repo root, in PowerShell (Windows)
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

<details><summary>macOS / Linux equivalent</summary>

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```
</details>

Then, every time you want to run it:

```powershell
cd backend
.\.venv\Scripts\Activate.ps1          # activates the venv for this terminal
uvicorn app.main:app --reload
```

Interactive API docs are at http://localhost:8000/docs. A `.env` file is
optional — `backend/.env.example` shows the settings you can override (JWT
secret, token lifetime, seed admin credentials); the defaults work out of the box.

> If PowerShell blocks `Activate.ps1`, either run
> `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, or skip activation
> and call the venv directly: `.\.venv\Scripts\python -m uvicorn app.main:app --reload`.

### 2. Frontend web app → http://localhost:5173

In a **second terminal**:

```powershell
cd frontend
npm install        # first time only
npm run dev
```

Open http://localhost:5173. The Vite dev server proxies `/api/*` to the backend
on port 8000, so keep terminal 1 running. Sign in with the seeded admin
(`admin@collagencrm.com` / `admin1234` — see the table below).

### Tests

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
pytest
```

136 tests, ~4 seconds. `pytest` re-seeds a fresh in-memory store per test.

## Default accounts (seeded)

| Role  | Email                     | Password    |
| ----- | ------------------------- | ----------- |
| admin | `admin@collagencrm.com`   | `admin1234` |
| rep   | `dana@collagencrm.com`    | `rep1234`   |
| rep   | `miles@collagencrm.com`   | `rep1234`   |
| rep   | `priya@collagencrm.com`   | `rep1234`   |

The admin email/password can be overridden via `SEED_ADMIN_EMAIL` /
`SEED_ADMIN_PASSWORD` in `backend/.env`.

## Commission model

One shared **marginal (progressive)** schedule for every rep, keyed on the rep's
**box volume for the calendar month** of the sale (a box = 30 pouches; a sale's
`quantity` is a box count):

| Month-to-date boxes | Rate |
| ------------------- | ---- |
| 1 – 15              | 10%  |
| 16 – 49             | 15%  |
| 50 +                | 22%  |

Marginal: a rep starting a month fresh who logs one 30-box sale earns 15 boxes at
10% and 15 at 15%. The schedule is a single constant in
[`app/services/commission.py`](backend/app/services/commission.py) and is served
at `GET /api/commission/tiers`.

Because the tier depends on running monthly volume, **commission is computed live
on read**, not stored on the sale row — deleting or editing an earlier sale in a
month re-tiers the rest. Only `unit_price` is snapshotted at sale time.
`profiles.commission_pct` is kept in the schema for Phase-2 parity but is unused
(seeded as `0.0`).

## Decisions & assumptions

Where the brief left something open, the simplest reasonable call was made and
recorded here (rather than blocking):

- **Design system** was implemented from the spec's token table (dark slate +
  a `#14B8A6` teal accent, which the spec left open). The Perfect 10 storefront
  theme (`../perfect10-theme`: deep navy `#050B14`, aqua `#6FE3FF`, Fraunces /
  Hanken Grotesk / Geist Mono) is a closer visual match and can be adopted as a
  follow-up — it is token-level, so components would not change.
- **Product catalog** mirrors the storefront: 8 Marine Collagen flavors
  ($45 cost / $105 wholesale / $150 retail per box) + 2 lumiPEARL SKUs seeded
  inactive ("coming soon"). Three flavor names are confirmed (California Peach,
  Alishan Lychee, Matcha Latte); the other five are placeholders, flagged in
  `app/seed.py`.
- **Reps sell at wholesale.** `sales.unit_price` snapshots `product.wholesale_price`
  (not retail); revenue, `line_profit`, and commission all run on the wholesale
  figure. `retail_price` is carried for reference only. The commission schedule
  itself is unchanged — one shared marginal ladder, pooled across all products.
- **Soft-delete flag.** `customers`, `products`, **and `profiles`** carry an
  `is_active` boolean (the brief's field list omits it, but its "soft-delete
  customers/products" instruction requires it; profiles get the same treatment
  because sales and customers reference reps). Sales are hard-deletable (nothing
  depends on them) and deleting one returns its units to stock.
- **Demo email domain** is `@collagencrm.com`, not `.test` — the
  `email-validator` library rejects reserved TLDs. See `docs/bug-log.md`.
- **IDs** are UUID-style strings. Seed rows use fixed sentinel UUIDs
  (`…0000000000a1` etc.) so cross-entity references are stable and debuggable.
- **`created_at`** is stored as an ISO-8601 UTC string, matching how Supabase
  returns `timestamptz` in Phase 2.
- **Auth transport:** JSON login (`{email, password}`) + `Authorization: Bearer`
  header, rather than OAuth2 password-form flow.
- **Sales rows snapshot `unit_price` *and* `unit_cost`** at sale time so
  `line_total` and profit never drift when a product's price or cost is edited.
  `line_total`, `line_profit`, `commission_amount`, and `commission_pct` are
  computed on read. The brief's data model listed `sales.commission_pct` as a
  stored column and did not mention cost; the agreed commission model (marginal,
  keyed on monthly volume) makes a frozen per-sale rate meaningless, and a stable
  profit metric needs the cost snapshot. See the Commission model section above.
- **Dashboard & commission report are team-wide** for any authenticated user
  (not admin-gated); default period is the current calendar month. The revenue
  series is daily, or monthly for windows longer than a year.
- **A sale must be attributed to a rep.** A rep logging a sale always books it to
  themselves; an admin must pick the rep.
- **Bleeding-edge toolchain.** This environment has Python 3.14 / Node 25 /
  Vite 8 / React 19 / Tailwind 4 / react-router 7. Backend deps are pinned in
  `requirements.txt` to the versions that were tested.
- **Customers & products are editable by any authenticated user** (rep or
  admin); the brief did not restrict who manages them. Soft-delete is exposed as
  "Deactivate", with a "Reactivate" action on inactive rows.
- **Domain errors** are raised as typed exceptions (`app/services/errors.py`)
  and mapped to HTTP status codes by one handler in `app/main.py`, so route
  handlers stay thin.

## Frontend routes (so far)

| Route         | Page       | Notes                                      |
| ------------- | ---------- | ------------------------------------------ |
| `/login`      | Login       | public                                     |
| `/dashboard`  | Dashboard   | KPI tiles + revenue trend (Recharts) + rep leaderboard; period presets |
| `/customers`  | Customers   | table + add/edit modal, search, soft-delete |
| `/inventory`  | Inventory   | table + add/edit/restock, low-stock flag   |
| `/sales`      | Sales       | filterable order table + log-a-sale / edit / delete, filtered totals |
| `/commissions`| Commissions | per-rep report table + totals, period + rep filters |
| `/team`       | Team        | **admin only** — profile CRUD, activate/deactivate |
| `/`, `*`      | →           | redirect to `/dashboard`                    |

Chart-heavy pages (`/dashboard`) are lazy-loaded so Recharts stays out of the
initial bundle. A render-time error on any page is caught by an `ErrorBoundary`
inside the `Layout` (the nav stays usable). Any `401` from the API tears the
session down and bounces to `/login`.

Theme toggle (dark default) lives in the top bar; choice persists in
`localStorage`. The JWT is stored in `localStorage` and attached by the API
client in `src/lib/api.ts`, which also exposes `apiGetOptional()` (404 → `null`).

## Sprint status

- [x] **Sprint 1** — Foundations, mock data layer, auth. `pytest` green (29 tests).
- [x] **Sprint 2** — Customers & Inventory. Full CRUD for both entities, Login +
  Layout + protected routes + API client, Customers & Inventory pages.
  `pytest` green (61 tests); end-to-end CRUD verified through the Vite proxy.
- [x] **Sprint 3** — Sales & commission logic. Log-a-sale (price snapshot, stock
  decrement, insufficient-stock rejection), filterable sales list, marginal
  monthly commission schedule, Sales page. `pytest` green (102 tests);
  commission + live-recompute verified end-to-end.
- [x] **Sprint 4** — Dashboard & commissions report. `GET /api/dashboard`
  (totals, daily revenue series, rep leaderboard) and `GET /api/commission/report`
  (per-rep, per-period); Dashboard page (KPI tiles + trend + leaderboard charts)
  and Commissions page. `pytest` green (116 tests); dashboard/report numbers
  verified to reconcile with the raw sales end-to-end.
- [x] **Sprint 5** — Full pass & demo-ready. Full **profile CRUD** (Team page,
  admin-only) with soft-delete + guards (no self-deactivation, no removing the
  last admin; deactivated accounts can't log in or take new sales). Every list
  endpoint has its filters; typed errors + a catch-all 500 handler; frontend
  `ErrorBoundary` + automatic sign-out on `401`. No bare `except: pass`.
  `pytest` green (**134 tests**); the demo checkpoint (admin logs in → adds
  rep/customer/product → logs a sale → dashboard & commission report reflect it)
  verified end-to-end from a clean seed.
- [ ] Phase 2 — Supabase migration

### Demo checkpoint walkthrough

Start both servers (mock data, no DB). Log in as `admin@collagencrm.com` /
`admin1234`, then: **Team → + Add person** (role rep), **Customers → + Add
customer**, **Inventory → + Add product**, **Sales → + Log a sale** for the new
rep. The sale's commission follows the marginal monthly schedule; **Dashboard**
KPIs + leaderboard and the **Commissions** report both move to match, and the
product's stock drops.
