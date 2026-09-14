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

181 tests, ~9 seconds. `pytest` re-seeds a fresh in-memory store per test.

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
`quantity` is a box count). The **default** schedule:

| Month-to-date boxes | Rate |
| ------------------- | ---- |
| 1 – 15              | 10%  |
| 16 – 49             | 15%  |
| 50 +                | 22%  |

Marginal: a rep starting a month fresh who logs one 30-box sale earns 15 boxes at
10% and 15 at 15%. The default lives in
[`app/services/commission.py`](backend/app/services/commission.py) (the pure
math); the **live schedule is admin-editable** and stored row-per-tier in
`db.commission_tiers` (see
[`app/services/commission_service.py`](backend/app/services/commission_service.py)):

| Verb + route                       | Who   | What                                             |
| ---------------------------------- | ----- | ----------------------------------------------- |
| `GET /api/commission/tiers`        | any   | the current schedule (`{from_box, to_box, rate_pct}`) |
| `PUT /api/commission/tiers`        | admin | replace the whole schedule (validated atomically) |
| `POST /api/commission/tiers/reset` | admin | restore the built-in default                     |

A schedule must have exactly one open-ended top tier and distinct, increasing box
limits; an invalid `PUT` is rejected `422` and the old schedule stays in force.

Because the tier depends on running monthly volume, **commission is computed live
on read**, not stored on the sale row — deleting or editing an earlier sale in a
month re-tiers the rest, and editing the schedule re-prices every sale. Only
`unit_price` / `unit_cost` are snapshotted at sale time.
`profiles.commission_pct` is kept in the schema for Phase-2 parity but is unused
(seeded as `0.0`).

### Manual adjustments (bonuses / deductions)

An admin can attach ad-hoc dollar amounts to a rep — a positive **bonus** or a
negative **deduction** — each with a reason and an effective date. They are
stored in `db.commission_adjustments` and **added to the tier commission** in the
commission report (`base_commission` + `adjustments` = `commission`) and in the
dashboard totals / leaderboard / trend, filtered to the selected period.

| Verb + route                                | Who   |
| ------------------------------------------- | ----- |
| `GET /api/commission/adjustments`           | admin |
| `POST /api/commission/adjustments`          | admin |
| `PATCH /api/commission/adjustments/{id}`    | admin |
| `DELETE /api/commission/adjustments/{id}`   | admin |

### Demo data helper

`POST /api/dev/generate-sales` (admin only) fabricates random sales history for
one rep (`{"rep_id": "…", "months": 3}`) or the whole team (omit `rep_id`).
Generated rows snapshot price/cost and decrement stock exactly like a real sale,
so every downstream number stays consistent. The startup seed uses the same
generator for ~4 months of history across the three seeded reps. The Team page
exposes it per rep as a **Demo sales** button.

## QR rep attribution

Every rep has a personal QR code. Scanning it opens the Log-a-sale form with
that rep pre-filled and **locked** — fill in customer / product / quantity and
save, and the sale is credited to them. The role check that already governed
sales (a rep can only log for themselves; an admin can log for anyone) is the
security boundary here too — scanning someone else's code doesn't bypass it,
it just pre-fills the field the rule was always going to check.

- **`GET /api/profiles/me/qr.svg`** (any authenticated user) and
  **`GET /api/profiles/{profile_id}/qr.svg`** (admin only) return an SVG QR
  encoding `{PUBLIC_BASE_URL}/r/{profile_id}` — built server-side with the
  `qrcode` package (`app/services/profile_service.py::qr_svg`), never
  regenerated on the frontend. `me/qr.svg` is registered before the
  `{profile_id}` routes so it isn't swallowed by them (see `docs/bug-log.md`
  for the general pitfall).
- **`PUBLIC_BASE_URL`** (`backend/.env`, default `http://localhost:5173`) is
  the base the QR encodes. Point it at a tunnel URL to test scanning from a
  phone — see "Testing the scan flow on a real phone" below.
- **`/r/:repId`** (frontend) is that URL's path — it immediately forwards to
  `/sales?rep_id=:repId`. An unauthenticated visitor is bounced through
  `/login` first (the existing session-redirect, `state.from`, carries the
  path through — see Decisions below) and lands on the same place after
  signing in.
- **`/scan`** opens the rear camera (`window.BarcodeDetector` where available,
  `@zxing/browser` otherwise) full-viewport, decodes a QR, and — if it's a
  `/r/<id>` link — routes to `/sales?rep_id=<id>`; anything else shows "Not a
  valid CRM code" and keeps scanning. Reachable from the raised center button
  on the mobile bottom nav (`ScanFab`).
- **Sales page**: a `rep_id` query param pre-fills and locks the rep field
  (badge: "via QR scan") and is always sent as `rep_id` in the payload — for
  either role. An admin's save succeeds for any rep; a rep's save 403s unless
  it's their own id, surfaced as *"This sale would credit another rep — ask an
  admin to log it."* An unknown or deactivated rep id shows *"This rep code is
  invalid"* instead of silently falling back to the current user.
- **My QR** (`/qr`, any user) and **Rep QR** (`/team/:repId/qr`, admin, linked
  from a "Show QR" button per rep row on the Team page) both fetch the SVG
  through the authenticated API client and hand the page a `blob:` object URL
  — a plain `<img src="/api/...">` can't carry the app's bearer token (see
  `docs/bug-log.md`). "Download SVG" is the same blob URL with `download`.

### Testing the scan flow on a real phone

The camera API needs a secure origin. `http://localhost:5173` on the laptop
counts as one; your phone hitting the laptop's LAN IP over plain HTTP does
not — the camera will silently fail to start. Tunnel instead:

```powershell
cloudflared tunnel --url http://localhost:5173   # no account needed
# or: ngrok http 5173
```

Set `PUBLIC_BASE_URL` in `backend/.env` to the tunnel's `https://` URL and
restart the API so newly-generated QRs encode it, then open the same tunnel
URL on the phone. *(This step needs a physical device and wasn't run as part
of this change — the flow above is what to run to verify it.)*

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
- **Customers are editable by any authenticated user** (rep or admin); the
  brief did not restrict who manages them. Soft-delete is exposed as
  "Deactivate", with a "Reactivate" action on inactive rows. **Products
  (Inventory) are admin-only to write** (user request, post-Sprint-6): any
  authenticated user can still read the product list / stock levels (needed to
  log a sale), but create / edit / restock / deactivate require admin —
  `require_admin` on those four routes, and the Inventory page hides
  Add/Edit/Restock/Deactivate for a rep account entirely rather than just
  disabling them.
- **Domain errors** are raised as typed exceptions (`app/services/errors.py`)
  and mapped to HTTP status codes by one handler in `app/main.py`, so route
  handlers stay thin.
- **Commission schedule is data, not code.** The tier ladder is seeded from the
  `commission.py` default into `db.commission_tiers` and edited via a
  full-replace `PUT` (never a partial edit, so the schedule is never briefly
  invalid). Manual adjustments are a separate entity added on top of the tier
  math rather than a mutation of it, so `base_commission` stays auditable.
- **No `/sales/new` page.** Log-a-sale has always been a modal on `/sales`, not
  a separate route, so the QR deep-link forwards to `/sales?rep_id=<id>` and
  the Sales page opens/pre-fills that same modal on mount instead of adding a
  parallel page for one entry path.
- **Session redirect uses router `state`, not a `?next=` query param** (see
  `ProtectedRoute` / `LoginPage`, predates this sprint) — `state.from` already
  carries the deep-link path (`/r/<id>`) through login and back, so nothing
  needed to change there for the QR flow to work post-login.
- **One raised Scan button, not a FAB *and* a nav button.** The brief describes
  both a floating corner `ScanFab` and a raised center button on the bottom
  nav; shipping both would be two controls for the same action. `ScanFab` *is*
  the bottom nav's raised center button (embedded, not floating separately) —
  reachable from every page below `md:` without a redundant second control.
- **Misattribution is a 403, not a silent correction.** Before this sprint, a
  rep naming a different `rep_id` was quietly overwritten to themselves
  (`sales_service._resolve_rep_id`) — fine until a QR scan needs that attempt
  to be visibly rejected. Now it's an explicit `ForbiddenError`; see
  `docs/bug-log.md`.
- **Bottom sheet, not a second modal system.** Mobile filter panels reuse the
  same look as `Modal` (`components/BottomSheet.tsx`) but anchor to the bottom
  of the screen instead of centering, since a full center dialog for 2-5
  filter fields the user is about to dismiss right back felt heavier than
  necessary; the desktop inline filter row is unchanged.

## Frontend routes (so far)

| Route         | Page       | Notes                                      |
| ------------- | ---------- | ------------------------------------------ |
| `/login`      | Login       | public                                     |
| `/dashboard`  | Dashboard   | KPI tiles + revenue trend (Recharts) + rep leaderboard; period presets |
| `/customers`  | Customers   | table + add/edit modal, search, soft-delete |
| `/inventory`  | Inventory   | table + low-stock flag; add/edit/restock/deactivate are **admin only**, read-only for reps |
| `/sales`      | Sales       | filterable order table + log-a-sale / edit / delete, filtered totals |
| `/commissions`| Commissions | per-rep report (base / adjustments / total), period + rep filters; **admin also**: editable tier schedule + manual adjustments |
| `/team`       | Team        | **admin only** — profile CRUD, activate/deactivate, per-rep "Demo sales" + "Show QR" |
| `/qr`         | My QR       | any user — this account's rep-attribution QR |
| `/team/:repId/qr` | Rep QR  | **admin only** — a specific rep's QR |
| `/r/:repId`   | (redirect)  | the URL a rep's QR encodes → forwards to `/sales?rep_id=:repId` |
| `/scan`       | Scan        | full-viewport camera QR scanner (outside the sidebar/nav chrome); lazy-loaded (`@zxing/browser` fallback decoder is sizeable) |
| `/`, `*`      | →           | redirect to `/dashboard`                    |

Chart-heavy pages (`/dashboard`, `/scan`) are lazy-loaded so Recharts /
`@zxing/browser` stay out of the initial bundle. A render-time error on any
page is caught by an `ErrorBoundary` inside the `Layout` (the nav stays
usable). Any `401` from the API tears the session down and bounces to
`/login`.

Theme toggle (dark default) lives in the top bar; choice persists in
`localStorage`. The JWT is stored in `localStorage` and attached by the API
client in `src/lib/api.ts`, which also exposes `apiGetOptional()` (404 → `null`)
and `fetchBlob()` (binary responses that still need the auth header — QR SVGs).

## Mobile

Below the `md:` breakpoint: the sidebar hides in favor of a **bottom tab bar**
(Dashboard / Sales / Customers / Inventory) with a raised center **Scan**
button (`ScanFab`); Commissions, Team, My QR, the theme toggle, and sign-out
move into a hamburger menu in the header (`useIsMobile`, `Layout.tsx`). The
Customers, Inventory, and Sales list pages swap their table for stacked cards,
and their filter controls move into a bottom sheet (`components/BottomSheet.tsx`)
opened from a "Filters" button; the dashboard's rep leaderboard swaps its bar
chart for a ranked list (bars don't read well at that width). The Log-a-sale
form's submit row is sticky at the bottom of the modal on mobile, padded for
`env(safe-area-inset-bottom)`. Buttons carry a 44px minimum touch target below
`md:` (`min-h-11 md:min-h-0` in the shared `Button`).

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
- [x] **Post-Sprint 5** — Admin commission controls: editable tier schedule
  (`PUT`/`reset` on `/api/commission/tiers`) and manual per-rep adjustments
  (`/api/commission/adjustments`), both flowing live into the commission report
  and dashboard. Seed history expanded to ~4 months; `POST /api/dev/generate-sales`
  demo helper. `pytest` green (**164 tests**).
- [x] **Sprint 6** — QR rep attribution + mobile pass, still 100% mock data.
  `GET /api/profiles/me/qr.svg` + `/{profile_id}/qr.svg` (SVG, `qrcode` package);
  `/scan` camera decode → `/r/:repId` deep link → Sales pre-fills & locks the
  rep, sending `rep_id` for either role so the existing self-attribution rule
  (now an explicit 403, not a silent correction) is the actual gate; My QR /
  Rep QR pages via authenticated blob fetch. Mobile pass: bottom tab bar +
  raised Scan button + hamburger menu, card views + bottom-sheet filters on
  Customers/Inventory/Sales, sticky log-a-sale submit, 44px touch targets,
  list-not-bars leaderboard on narrow screens. `pytest` green (**176 tests**);
  the rep→rep 403 / admin→rep 201 / rep→self 201 scenarios verified live
  against a running server. **Not done:** the real-phone + tunnel test (needs
  a physical device) — see "Testing the scan flow on a real phone" above.
- [x] **Post-Sprint 6** — Inventory locked to admin: create / edit / restock /
  deactivate on `/api/products` now require `require_admin`; reads (list,
  low-stock, get) stay open to any authenticated user, since a rep still needs
  to see stock when logging a sale. Inventory page hides those actions (and
  "+ Add product") entirely for a rep account rather than disabling them.
  `pytest` green (**181 tests**).
- [ ] Phase 2 — Supabase migration

### Demo checkpoint walkthrough

Start both servers (mock data, no DB). Log in as `admin@collagencrm.com` /
`admin1234`, then: **Team → + Add person** (role rep), **Customers → + Add
customer**, **Inventory → + Add product**, **Sales → + Log a sale** for the new
rep. The sale's commission follows the marginal monthly schedule; **Dashboard**
KPIs + leaderboard and the **Commissions** report both move to match, and the
product's stock drops.
