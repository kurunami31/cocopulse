# CocoPulse — backlog

## Next up

- [ ] **Real-time market tracer** for coconut and copra prices — needs a data-source
      decision first: manual daily entry, a scheduled CSV pull, or a public index.
- [ ] **PDF report export** — reports export to Excel only; no PDF library is installed.
- [ ] **Review changes** — read the diff end to end before the next milestone.

## Testing log

**Smoke sweep — done.** 16 routes at 1280, 375 and 414, light and dark.

- 0 horizontal-overflow failures at 375 and 414 across every route (dashboard, analytics,
  collection, reports, admin and the admin ledger)
- 0 console errors; no mojibake left in any template, stylesheet or script
- Empty states verified against a cleared database (login accounts kept): dashboard, yield,
  price trends, benchmarking, validation queue and advisories all show their own copy, no 500s
- Landing falls back to the 12-month sample series when there are no approved records
- End to end: record harvest → queued → approve → dashboard total moved from 108,791 kg to
  109,124 kg and the yield table recalculated
- Imports: CSV and XLSX for all six datasets — title rows, blank rows mid-file, BOM,
  `PHP 52.40` currency, Excel serial dates, duplicates, bad IDs, missing columns and old
  `.xls` files. Row numbers stay Excel-accurate after blank rows are skipped.
- Exports: both XLSX downloads return a valid workbook (`PK` header, ~5 KB)
- 3D season chart: drag, arrow-key stepping, Escape reset, hover readout, grow-in on scroll,
  reduced-motion fallback, light/dark, 375/414/768/1280
- Scoping: 16 automated tests in `accounts/tests.py` (analyst, two officers, unassigned
  officer, superuser). Verified live against the seeded demo — the same week shows
  26,921 kg for Badas, 40,829 kg for Dahican and 108,791 kg for the analyst; the queue,
  record forms, advisories, badge, yield table and both exports follow the same rule, and
  an officer posting another cooperative's record id gets a 404 instead of a write.
- Mobile menu: real touch taps in an emulated iPhone at 375 — the drawer opens from both the
  hamburger and the bottom bar, every menu item hit-tests to itself, a tap navigates, and
  Escape/scrim close restores the page. Desktop sidebar unchanged at 1280.
- About hero: measured at 375/960/1152 in both themes — the mark block is centred on the copy
  column at desktop and stacks under it on phones, no overflow, both hero links hit-test clean.

**Still to test:** PDF export and real-time data (both unbuilt), plus a keyboard-only pass
through the forms and the modal-free flows.

## Done

- [x] **Mobile drawer was unreachable** — `.shell` set `z-index: 1`, which trapped the
      sidebar and the scrim in their own stacking context: the page-level scrim (z 55) painted
      over the open drawer (z 60), so every tap on a menu item landed on the scrim and merely
      closed the drawer. The bottom bar (z 70) also covered the drawer's account footer. The
      shell no longer creates a stacking context; the drawer sits at 80 and the scrim at 72,
      above the bar and below the drawer. Taps now land on the item that was tapped.
- [x] **About hero balance** — the wordmark sat alone in the right half with a large empty
      area around it. It now sits on a quiet plate with a `Yield per farm · Copra price by
      buyer · Field advisory` caption beneath, sized and centred to match the copy column.
      On phones the pill CTA keeps one line (icon-only chip) and the caption loses its
      separators when it wraps.
- [x] **Per-cooperative data scoping** — an officer signed in to one cooperative sees only
      that cooperative: dashboard totals, yield, prices, benchmarking, the validation queue,
      the record forms (the farm and cooperative pickers shrink to their own), advisories,
      the sidebar badge and both spreadsheet exports. Analysts, agency accounts and
      superusers keep the citywide view; an officer with no cooperative assigned is left
      unscoped rather than shown an empty application. Imports refuse rows belonging to
      another cooperative and report the spreadsheet row number. The topbar names the
      cooperative in view, and the export filename carries it too.
- [x] **Multi-format data importer** — one page, six datasets (harvest, copra price, tree
      condition, weather, farmers, farms), CSV or XLSX. Each row is validated on its own;
      the report lists the spreadsheet row number and the reason for every skip, detects
      duplicates, and offers a downloadable header-only template in either format.
- [x] **Interactive 3D season chart** — a hand-built CSS 3D bar chart of the last twelve
      months of approved volume on the landing page. Drag to turn, arrow keys step through
      the months, Escape resets. The same data is repeated in a screen-reader list and the
      chart collapses under `prefers-reduced-motion`.
- [x] **Mojibake repair** — every double-encoded character (`â€”`, `â†’`, `Â·`, `â€¦`) in
      templates, CSS and JS restored to its real glyph.
- [x] **Landing / welcome page** — `/` serves a public landing to visitors and the dashboard
      to signed-in users, so every existing dashboard link still works.
- [x] **Move Documentation and Report an issue to the About page** — removed from the
      sidebar utility links and added as a Resources card on About.
- [x] **Move About out of the dashboard chrome** — `/about/` is a standalone public page
      sharing the landing page's pill nav and dark footer.
- [x] **Review the footer** — brand + tagline, page links and privacy note, credit centred
      and copyright-marked, no second sign-in.
- [x] **Public-site mobile polish** — footer reads as two columns under 800px, hero actions
      centre on phones, About prose is justified.
- [x] **Admin page fixing and editing** — change lists scroll inside a fixed-height ledger
      with a sticky header; pagination stays outside the scroll area.
- [x] **Admin mobile navigation** — off-canvas sidebar below 768px with a scrim.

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
