# Bug log

One line per real bug found and fixed: symptom -> root cause -> fix.

## Sprint 1

- **Login returned 422 for the seeded admin.** Symptom: `POST /api/auth/login`
  with valid seed credentials failed Pydantic validation. Root cause: seed data
  used `@*.test` email addresses, and `email-validator` (behind `EmailStr`)
  rejects reserved/special-use TLDs like `.test`. Fix: switched all demo email
  domains to `@collagencrm.com` (and matching customer domains).

- **PyJWT `InsecureKeyLengthWarning` in the test run.** Symptom: noisy warnings
  during `pytest`. Root cause: default `JWT_SECRET` was 25 bytes; PyJWT 2.13
  warns below 32 bytes for HS256. Fix: lengthened the dev default secret and the
  forged-token test's key past 32 bytes.

- **Test suite ran for 4+ minutes.** Symptom: `pytest` wall time swung from ~20s
  to ~280s under machine load. Root cause: the `db` fixture re-seeds per test,
  and seeding hashes 4 passwords with bcrypt at cost factor 12. Fix: made the
  work factor configurable (`bcrypt_rounds`, default 12) and set
  `BCRYPT_ROUNDS=4` in `tests/conftest.py`. Suite now runs in <1s.

## Sprint 2

- No functional bugs surfaced. End-to-end CRUD (login → add/edit/soft-delete
  customer, add/restock/edit product, duplicate-SKU rejection, low-stock route)
  passed on the first run through the Vite dev proxy.

## Sprint 3

- **Mid-sprint model change (not a bug), logged for context.** Flat per-rep
  `commission_pct` was replaced by a shared marginal schedule keyed on the rep's
  monthly box volume. Commission moved from a stored column to a live
  computation; `sales` rows now store only `unit_price` as a snapshot.
  `profiles.commission_pct` and the `SALE_FIELDS` shape test were updated.
- **Commission test compared a rounded value to an unrounded one.** Symptom: a
  snapshot test asserted `commission_amount == line_total * 0.08` and failed by
  0.0016. Root cause: the service rounds to cents, the expected value did not.
  Fix: round the expectation; pure-math cases moved to `test_commission.py`.

## Sprint 4

- **`unit_cost` added as a second sale snapshot.** The dashboard's profit metric
  needs cost-at-sale-time; the brief only snapshotted `unit_price`. Added
  `sales.unit_cost` (parallel to `unit_price`), updated seed + `SALE_FIELDS`.
  Verified: editing a product's `cost_price` afterwards leaves historical profit
  unchanged.
- **Wide date windows produced a 36k-point series.** Symptom: `GET /api/dashboard`
  with a multi-decade custom range returned one point per day (~36,500 items).
  Root cause: the series always bucketed by day. Fix: windows longer than ~370
  days now bucket by month.
- No calculation bugs: dashboard totals, the daily series, the leaderboard, and
  the commission-report totals all reconcile with an independent sum over the
  raw sales (checked in tests and end-to-end).
