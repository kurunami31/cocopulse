# Implementation Plan: CocoPulse API v1 (read-only)

## Overview

The backlog lists "REST API not built" as an open gap. This plan adds a read-only JSON
API over the same data the dashboard already shows, so a partner system — a mobile field
app, an agency intake script, a spreadsheet puller — can read approved records without a
browser session. It is a new Django app, `api`, and it changes nothing that already works.

## Architecture Decisions

- **New app `api`**, registered in `INSTALLED_APPS`. The existing `analytics`,
  `collection` and `registry` apps stay untouched apart from one footer link.
- **Hand-rolled views, no new dependency.** The project already returns JSON from
  `analytics.views.market_live` by hand, so the API follows the same route instead of
  pulling in Django REST Framework. Nothing new to install or migrate beyond our own model.
- **Key authentication, not sessions.** A key is `cp_` + 8 hex prefix + 32 hex secret. The
  plaintext is shown once when issued; only a SHA-256 hash is stored. `Authorization:
  Bearer <key>` and `X-API-Key: <key>` are both accepted.
- **Scope travels with the key.** A key bound to a cooperative reads only that
  cooperative; a key with no cooperative reads the citywide dataset, the same rule
  `accounts.scoping.cooperative_for` applies to users. This keeps one scoping rule in the
  project rather than two.
- **Read-only.** Every route is GET; anything else is 405.
- **Predictable envelope.** Every success is `{"data": ..., "meta": {...}}`; every failure is
  `{"error": {"code": ..., "message": ...}}` with the matching HTTP status.
- **Paging and filters.** List routes take `limit` (default 50, max 200) and `offset`;
  `harvests` also takes `from` and `to` dates. Bad values are 400, not 500.
- **Light throttle.** A per-key counter in the cache allows 120 requests a minute and
  answers 429 past that. Enough to show the behaviour and to protect a shared key.
- **Audit.** Each successful call stamps `last_used_at` and increments `request_count`, so
  a key can be reviewed or revoked from the admin.
- **Docs page at `/api/docs/`** built from the public shell (same nav and footer as About),
  so a partner can read the contract without signing in.

## Public contract

| Method | Path | Scope | Returns |
|---|---|---|---|
| GET | `/api/v1/` | any key | service name, version, key scope, endpoint index |
| GET | `/api/v1/kpis/` | key | cooperative, farmer, farm, harvest and volume totals, pending count |
| GET | `/api/v1/market/` | key | latest approved quote per buyer, change, citywide average |
| GET | `/api/v1/prices/` | key | month, average price per kg |
| GET | `/api/v1/yield/` | key | farm, area, total kg, yield per hectare |
| GET | `/api/v1/harvests/` | key | paged approved harvest rows, `from`/`to` filters |
| GET | `/api/v1/cooperatives/` | citywide key only | cooperative registry rows |
| GET | `/api/v1/advisories/` | key | advisory messages with channel and status |

Errors: 401 no/invalid/inactive key, 403 scoped key on a citywide-only route, 400 bad
parameter, 404 unknown path (JSON), 405 wrong method, 429 throttled.

## Task List

### Phase 1: Foundation (key auth + index)

- [ ] Task 1: `ApiKey` model (name, prefix, key_hash, cooperative, is_active,
      last_used_at, request_count), migration, admin registration.
      *Accept:* migrating creates the table; the admin lists keys; `issue_api_key`
      prints a token once and stores only its hash.
- [ ] Task 2: auth layer + `/api/v1/` index.
      *Accept:* missing, malformed, unknown and inactive keys all return 401 JSON;
      a valid key returns the index with its own scope; POST returns 405.

### Checkpoint: Foundation
- [ ] `manage.py check` clean, Phase 1 tests pass

### Phase 2: Data routes

- [ ] Task 3: `kpis`, `market`, `prices`, `yield`, `advisories`, `cooperatives`.
      *Accept:* a scoped key sees only its cooperative on every route; a citywide key sees
      all; pending harvests and prices never appear; `cooperatives` is 403 for scoped keys.
- [ ] Task 4: `harvests` with paging and date filters.
      *Accept:* `limit`/`offset` paging with a correct `meta` block, limit capped at 200,
      bad limit/offset/date → 400, `from`/`to` inclusive.
- [ ] Task 5: throttle and audit.
      *Accept:* the 121st call in a minute is 429; every successful call moves `last_used_at`
      and raises `request_count`.

### Checkpoint: Data routes
- [ ] Whole test suite green (`manage.py test`)

### Phase 3: Docs and wiring

- [ ] Task 6: `/api/docs/` template on the public shell, endpoint table and a curl sample,
      link from the public footer, mention in the About closing note.
      *Accept:* page renders at 1280 and 375, light and dark, no overflow, links resolve.
- [ ] Task 7: `seed_demo` issues a demo key and prints it; README/RUNBOOK note.

### Checkpoint: Complete
- [ ] Full suite green, live call against the running server returns real data
- [ ] `TODO.md` updated, committed and pushed

## Risks and Mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| A key leaks through the docs or seed output | High | Only the hash is stored; docs show a placeholder; the demo key is marked local-only |
| Two scoping rules drift apart | Med | Reuse the same "cooperative or citywide" idea as users, documented in one module |
| Hand-rolled JSON drifts from the dashboard numbers | Med | Call the same `analytics.services` functions the views call; Decimal/date encoded explicitly |
| Throttle counter shared across tests | Low | Reset the cache in test setup |

## Open Questions

- None blocking. The SMS gateway and a real external price feed stay out of scope.
