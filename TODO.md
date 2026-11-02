# CocoPulse — backlog

## Next up

- [ ] **Add more features for development** — to be scoped.
- [ ] **Real-time market tracer** for coconut and copra yields/prices — live or near-live
      price feed with a moving chart and threshold alerts.
- [ ] **Test** — full pass across every page, both themes, desktop + mobile.
- [ ] **Find bugs & fix** — from that pass.
- [ ] **Review changes** — read the diff end to end before the next milestone.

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
