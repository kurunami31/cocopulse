# CocoPulse — backlog

## Next up

- [ ] **Add more features for development** — to be scoped.
- [ ] **Real-time market tracer** for coconut and copra yields/prices — live or near-live
      price feed with a moving chart and threshold alerts.
- [ ] **Find bugs & fix** — from the deeper interaction pass below.
- [ ] **Review changes** — read the diff end to end before the next milestone.

## Testing log

**Smoke sweep — done.** 16 routes checked in both themes at desktop width:

`/` · `/about/` · `/profile/` · `/yield/` · `/price-trends/` · `/benchmarking/` ·
`/collection/harvest/new/` · `/collection/price/new/` · `/collection/tree/new/` ·
`/collection/import/` · `/collection/queue/` · `/collection/advisories/` ·
`/collection/advisories/new/` · `/reports/` · `/admin/` · `/admin/collection/harvestrecord/`

- 15/15 route and content assertions pass (landing vs dashboard split, sidebar/footer
  link move, About Resources card, ledger markup)
- 0 horizontal-overflow failures in light or dark
- Admin ledger verified: 617px box holding 3,733px of rows, sticky header, pagination
  outside the scroll area

**Still to test** (the deeper pass):

- Mobile widths (375 / 414) across the same routes
- End-to-end flows: record harvest → approve → analytics updates; CSV import; report export
- Keyboard-only traversal and focus order
- Form validation and error states
- Empty states on a freshly migrated database (before `seed_demo`)

## Done

- [x] **Landing / welcome page** — `/` now serves a public landing to visitors and the
      dashboard to signed-in users, so every existing dashboard link still works. Hero
      carries the real dashboard screenshot, the five service stages and who it is for.
- [x] **Move Documentation and Report an issue to the About page** — removed from the
      sidebar utility links (which now only hold About) and added as a Resources card.
- [x] **Review the footer** — rebuilt into three groups: brand + tagline, page links
      (About / Documentation / Report an issue), and the privacy note with the year.
- [x] **Admin page fixing and editing** — change lists scroll inside a fixed-height
      ledger (617px holding 3,733px of rows) with a sticky header; pagination stays
      outside the scroll area so it is always reachable.

## Known gaps

- Per-cooperative data scoping: officers can currently see every cooperative.
- SMS dispatch is stubbed (no gateway wired).
- Reports export to Excel; PDF is not implemented.
- SQLite locally; PostgreSQL for deployment.
- REST API not built.

## Running locally

```bash
cd cocopulse-web
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

Logins: `admin/admin123` · `officer/officer123` · `agency/agency123`
