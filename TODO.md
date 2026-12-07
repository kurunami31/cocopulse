# CocoPulse — backlog

## Next up

- Nothing queued. The remaining work is the scope boundary recorded under Known gaps:
  an external price feed, a live SMS gateway behind the shipped provider interface,
  and PostgreSQL deployment.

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
- About hero glass plate: the wordmark card is now frosted glass — checked at 1152 and 375 in
  both themes, 0 overflow (375 scrollWidth 365), the wordmark stays crisp over the tint, the
  caption stays legible, and both hero links still hit-test clean.
- PDF export: both documents fetched as `officer` (Badas), `officer2` (Dahican) and `admin`
  (citywide) and parsed back with pypdf — one page each, `Page 1 of 1`, the cooperative's name
  in the masthead, and the totals matching the dashboard (26,921 / 40,829 / 108,791 kg). The
  filenames carry the cooperative slug. An empty dataset renders the "No approved harvest
  records yet" / "No approved price records yet" copy instead of an empty table. A real click
  in Chromium downloads `cocopulse_yield_badas-coconut-farmers-cooperative.pdf`.
- Reports page: 1280 and 375, both themes, 0 overflow; all four export links hit-test clean
  and the log below them is filtered to the signed-in officer's cooperative.
- Price report: the 12-month table now runs November 2025 → October 2026 with no missing
  month. The old seed stepped 30 days at a time, which drifted and skipped February entirely.
- Market board: 10 tests in `analytics/tests.py` cover the latest quote per buyer, the
  previous quote and its change, a buyer with only one quote, pending quotes staying off the
  board, the citywide and scoped tallies, case- and whitespace-insensitive buyer matching, the
  anonymous redirect, the officer and analyst payloads, and the 405 on POST.
- Market board layout: 4 columns at 1280, then buyer left and quote / change / date stacked
  right at 375, both themes, 0 overflow. The header row stays in the accessibility tree but is
  clipped on phones, and the 60-second poll still updates the same cells.
- Public nav chip: the citywide average opens a panel with the first four buyers, quote and
  change. Checked at 1280, 375 and 320 in both themes — no overflow, the panel sits inside the
  viewport, Escape closes it and returns focus to the chip, and an outside click closes it.
- About image edges: the white halo seen around the portraits and the logo in dark mode is
  gone — edge pixels bleed to the nearest solid colour and the light rim inside the mark is
  cleared. Verified at 1280 and 375 in both themes with the browser cache cleared.
- About page: "The web app" sits above the section list, "Project facts" now sits directly
  above "Source and documentation", and both read cleanly at 1280 and 375 in both themes.
  Double-encoded text introduced by a PowerShell rewrite (`Â·`, `â€”`, `â€™`) is repaired.

- Keyboard-only pass: sign-in and eleven more surfaces driven entirely from the keyboard —
  landing and About, the dashboard, the three record forms, the importer, the validation
  queue, reports and the market board. Tab order runs skip link → sidebar → page content with
  no trap and no invisible stop; every stop shows the focus ring (`--ring`); Enter submits the
  login form and the password prompt accepts Enter; Enter *and* Space toggle each sidebar
  group; Escape closes the nav chip and the phone drawer, both returning focus to the control
  that opened them. Two defects were found and fixed, below.
- Change review: read the market board, nav chip and About work end to end. The board's
  server-rendered `data-stamp` and the JSON row stamp are the same string, prices are
  `decimal_places=2` so the template's `floatformat:2` and the script's `toFixed(2)` cannot
  disagree, the poll stops itself on an expired session, and the pending/duplicate/scoping
  rules hold. No correctness defects; the two fixed below were the only findings.

- API automated: 47 tests in `api/tests.py` — key shapes and hashing, missing / malformed /
  unknown / revoked keys, both auth headers, cooperative and citywide scope on every route,
  the 403 on the registry for a scoped key, pending records staying out, paging bounds and
  the 200 cap, bad `limit` / `offset` / date as 400, the 429, per-key counters, a
  CSRF-enforced POST, and the staff key pages (issue, rotate, revoke, one-time token,
  403 for non-staff).
- API live: 28 checks over real HTTP against the demo server with a real token — 401s, the
  index, citywide kpis (3 cooperatives, 108,790.5 kg) against scoped kpis (1 cooperative,
  26,920.9 kg), the registry 403, the market board, paging meta, 400s, 405, JSON 404, the
  `no-store` header, `X-API-Key`, and the docs page. One defect surfaced that the unit tests
  could not: Django's CSRF middleware answered a POST with an HTML 403 before the view could
  return its documented 405. The API is now CSRF-exempt — it never reads a session or a
  cookie, so there is nothing for a cross-site request to borrow — and a
  `Client(enforce_csrf_checks=True)` test now covers it.
- API page: `/api/docs/` checked at 1280 and 375 in both themes, 0 overflow (375 scrollWidth
  365), the endpoint and error tables stack on phones, and the footer link resolves.

- SMS outbox: 14 automated tests in `collection/tests.py`, plus a live pass — the
  advisories page rendered the Send form for a draft, the view sent it (a
  `console-…` reference was recorded and the row moved to `sent`),
  `send_advisories --dry-run` listed the remaining draft without changing it, and the
  real run sent it and reported `1 sent, 0 failed`. The full suite then passed on
  Django 6.1.2 and on the pinned 5.2.20 LTS.
- API keys: 11 tests in `api/tests.py` cover the staff page — issuing citywide and
  scoped keys, the token being shown once, rotation carrying name/scope/note over,
  the old token answering `revoked_key`, a revoked key refusing a second rotation,
  revoke, POST-only actions, and the login/403 gates. A live pass through the real
  view issued a key, showed its token once, rotated it (old token 401
  `revoked_key`, replacement 200), revoked the replacement (401), and removed the
  test rows. `manage.py check` and `makemigrations --check` were clean; the full
  87-test suite passed on Django 6.1.2 and on the pinned 5.2.20 LTS.

**Still to test:** nothing outstanding for this milestone.

## Done

- [x] **API key management in the browser** — staff get `/api/keys/`, linked from
      the System navigation and the profile page. The page lists every key with
      its prefix, scope, status, last use and request count; it issues new keys,
      rotates one into a replacement with the same name, cooperative and note in a
      single transaction, and revokes with one click. The plaintext token is never
      stored: it is held in the session for exactly one page load and then dropped,
      matching the shell command. Rotating or revoking an already-inactive key is
      refused rather than silently repeated. Signed-in non-staff accounts get a
      403; visitors are sent to the login page.
- [x] **SMS dispatch with a pluggable provider** — advisories no longer stop at
      `draft`. A `SMSProvider` interface has two local implementations:
      `console` prints the message and returns a fake reference, `file` appends
      one JSON line per send to `cocopulse-web/var/sms-outbox.jsonl`. Sending is
      idempotent (a sent row is never re-sent), a provider failure marks the row
      `failed` with the reason instead of stopping a batch, and every send
      records its time and provider reference. Two entry points: a Send button
      on the advisories table (POST, cooperative-scoped, SMS only) and
      `python manage.py send_advisories [--provider] [--dry-run] [--limit]`.
      14 tests in `collection/tests.py` cover the contract, both providers,
      failures, the view and the command.
- [x] **Deployment-safe settings and pinned requirements** — `SECRET_KEY`,
      `DEBUG` and `ALLOWED_HOSTS` now read from `DJANGO_SECRET_KEY`,
      `DJANGO_DEBUG` and `DJANGO_ALLOWED_HOSTS` with demo-friendly defaults, so
      local runs need no setup and a real deployment needs no code edit.
      `requirements.txt` pins `Django>=5.2,<6.0` (the LTS line that still
      supports MySQL 8.0), and the SMS provider is configured through
      `SMS_PROVIDER` / `SMS_OUTBOX_PATH`.

- [x] **Read-only API (v1)** — `/api/v1/` serves the same approved records the dashboard
      shows as JSON, for the systems around the office rather than for a browser session. A
      key is `cp_` + 8 hex + 32 hex; only its SHA-256 hash is stored, and the token is
      shown once by the staff page at `/api/keys/` or by `python manage.py issue_api_key`.
      Scope travels with the key: bound to
      a cooperative it reads only that cooperative, unbound it reads the citywide dataset —
      the same rule the browser session uses. Eight routes (`index`, `kpis`, `market`,
      `prices`, `yield`, `harvests`, `advisories`, `cooperatives`), every one a GET, with
      `limit`/`offset` paging, `from`/`to` date filters on harvests, a 120-request-per-minute
      cap per key, and a `last_used_at` / `request_count` audit trail. Failures answer JSON
      too, so a client never parses an HTML error page. The contract is published at
      `/api/docs/` on the public shell, linked from the footer and from the About page.
- [x] **Sidebar groups told assistive tech nothing** — the collapsible Collect / Insights /
      Output buttons switched an `is-open` class and turned a chevron but never set
      `aria-expanded`, so a screen reader could not tell an open section from a closed one.
      The state now travels with the toggle and is set on first paint, and the rail flyout no
      longer leaves the expanded sidebar showing a closed chevron for a section that is open —
      each group re-reads its own state when the flyout closes.
- [x] **Live market board** — the dashboard opens with what buyers are paying today: one row
      per buyer, holding that buyer's latest approved quote, the quote before it and the change
      between the two, with a citywide or cooperative average above. A 60-second poll refreshes
      the cells in place and flashes only the values that moved; a dropped connection or an
      expired session is labelled rather than left spinning.
- [x] **Live market chip in the public nav** — the landing and About pages carry a working
      feature instead of another link: the citywide average, with a disclosure panel listing the
      first four buyers. It is a native `<details>`, so it opens without JavaScript; the script
      only adds Escape and outside-click closing. On phones the wordmark steps aside so the chip
      stays on the bar, and the panel spans the nav instead of hanging off the chip.
- [x] **The web app section on About** — six numbered cards under the hero explain what the
      product does (dashboard, market board, records, import and validation, reports, access),
      directly above the rest of the page.
- [x] **Portrait and logo edges** — the cut-out portraits carried a white fringe, and the dark
      logo kept a white matte inside the icon, both visible as bright specks in dark mode. Edge
      pixels are now bled from the nearest solid colour and the rims cleared; image URLs carry a
      version so browsers fetch the repaired files.
- [x] **About hero glass card** — the wordmark now sits on a frosted pane instead of a flat
      tinted plate: a translucent gradient, `backdrop-filter`: blur(18px) saturate(150%), a
      hairline highlight along the top edge, and a blurred green bloom behind it so the blur
      has something to refract. Dark mode gets its own pane and bloom; browsers without
      `backdrop-filter` fall back to an opaque tint that keeps the logo legible. The caption
      is raised above the bloom so it never paints over the labels.
- [x] **PDF report export** — the two reports now come as a printable A4 PDF built with
      ReportLab, not just a spreadsheet: a masthead, scope and provenance, three headline
      figures, the farm or month table, and buyer averages padded with the month-on-month
      change. Pages are numbered ("Page 1 of 1") and the footer carries the city. Figures
      round half-up so the paper and the screen never disagree by one; an empty dataset
      prints a sentence instead of a blank table. The export log records the cooperative,
      and an officer only sees their own exports. `reportlab>=4.0` added to requirements.
- [x] **Demo seed skipped February** — the twelve months were generated as 30-day steps from
      1 November, so the dates drifted (two records in December, none in February) and the
      charts and PDF showed a gap that looked like a bug. Seeded by calendar month now.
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

- Market prices come from approved records; there is no external feed or scheduled pull yet.
- SMS dispatch ships with local `console` and `file` providers; a live gateway (Semaphore,
  Twilio, ...) is one `SMSProvider` subclass plus `SMS_PROVIDER=<name>`.
- SQLite locally; PostgreSQL for deployment.
- CI runs the Django checks and the full test suite (`.github/workflows/tests.yml`); the
  responsive, theme and keyboard checks are still done by hand.

## Running locally

```bash
cd cocopulse-web
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

Logins: `admin/admin123` · `officer/officer123` · `agency/agency123`
