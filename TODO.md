# CocoPulse — backlog

Paused after the contrast/theme fixes. Pick these up next session.

## Next up

- [ ] **Landing / welcome page** — a public entry page (marketing/overview) before sign-in,
      or a first-run welcome for new cooperative officers.
- [ ] **Move Documentation and Report an issue to the About page** — take them out of the
      sidebar utility links so the sidebar only carries in-app navigation.
- [ ] **Review the footer** — content, layout and whether it needs links or a lighter form.
- [ ] **Add more features for development** — to be scoped.
- [ ] **Real-time market tracer** for coconut and copra yields/prices — live or near-live
      price feed with a moving chart and threshold alerts.
- [ ] **Test** — full pass across every page, both themes, desktop + mobile.
- [ ] **Find bugs & fix** — from that pass.
- [ ] **Review changes** — read the diff end to end before the next milestone.
- [ ] **Admin page fixing and editing** — long change lists should use the same scrollable
      ledger pattern as the app tables instead of growing the page, plus wider consistency
      edits so the admin keeps matching the app.

## Known gaps (carried over)

- Per-cooperative data scoping: officers can currently see every cooperative.
- SMS dispatch is stubbed (no gateway wired).
- Reports export to Excel; PDF is not implemented.
- SQLite locally; PostgreSQL for deployment.
- REST API not built.

## What was fixed last session

- Dark-mode logo: neutral-hue test so only the "Coco" ink recolours; the coconut,
  leaf and pulse line are preserved.
- Sidebar account chip no longer doubles as the theme toggle — it links to `/profile/`,
  and the theme is its own control. The admin has a third, separate setting.
- Contrast: muted label tokens failed AA in both themes (2.6:1 light, 3.5:1 dark).
  Raised to ~5:1+ and the admin to 5.07–6.85:1.
- Admin: one centred column, module caption strips, header log-out no longer styled as a
  filled button.

## Running locally

```bash
cd cocopulse-web
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

Logins: `admin/admin123` · `officer/officer123` · `agency/agency123`
