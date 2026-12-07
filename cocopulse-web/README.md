# CocoPulse Analytics — Web Prototype

A Django prototype of the CocoPulse Analytics service: coconut yield and copra price
analytics for cooperatives in Mati City, Davao Oriental.

![Dashboard](docs/dashboard.png)

## What this is (and isn't)

**This is a working prototype** built for a capstone research proposal (ITP 131).
It demonstrates the full data lifecycle: collection → validation → analytics →
reporting → public API. It runs locally on SQLite and is not hardened for
production deployment.

**This is not:** a production SaaS, a mobile app, a multi-tenant platform, or a
system with real SMS or external price feeds. Those are documented gaps.

---

## Features (MVP — implemented and tested)

### Core domain
- **Registry** — cooperatives, farmers, farms with area, variety, barangay.
- **Data entry** — mobile-friendly forms for harvest, copra price, and tree
  condition (responsive, touch-sized targets; no offline queue or sync).
- **Validation queue** — officers approve/reject each record; only approved data
  enters analytics. Full audit trail (who approved, when, from which row).
- **Advisory dispatch** — advice is composed as a draft, then sent through a
  pluggable SMS provider. Two local providers ship: `console` prints the
  message, `file` appends JSON lines to `var/sms-outbox.jsonl`. Each row keeps
  its status, send time and provider reference; failures record the reason.
  Send one from the advisories table, or batch with
  `python manage.py send_advisories`.

### Import / export
- **Six-dataset CSV/XLSX importer** — harvest, copra price, tree condition,
  weather, farmers, farms. Each row validated independently; downloadable
  header-only templates per dataset; duplicate detection; per-row error report
  with Excel-accurate row numbers; handles BOM, currency (`PHP 52.40`), Excel
  serial dates, blank rows mid-file, aliased column names.
- **Excel export** — yield and price reports as `.xlsx` with formatted headers.
- **PDF export** — ReportLab A4: masthead, scope/provenance, three headline
  figures, farm/month table, buyer averages with month-on-month change, page
  numbers, cooperative-scoped filenames. Empty datasets print a sentence
  instead of a blank table.

### Analytics & dashboard
- **Pandas engine** — yield per hectare, monthly production, price trends,
  price by buyer, farm benchmarking.
- **Chart.js charts** — monthly production, price trend, buyer comparison,
  benchmarking.
- **Live market board** — latest approved quote per buyer vs the previous
  quote, change (↑/↓/→), citywide/cooperative average. 60-second poll,
  graceful session-expiry handling.
- **3D season chart** — hand-built CSS-3D prism bars (12 months) on the
  landing page: drag to rotate, arrow keys step months, Escape resets,
  grow-in on scroll, `prefers-reduced-motion` fallback, screen-reader data
  list.

### Public API (read-only)
- `/api/v1/` — eight GET routes: `index`, `kpis`, `market`, `prices`, `yield`,
  `harvests`, `advisories`, `cooperatives`. Paging (`limit` default 50, max
  200; `offset`), date filters (`from`/`to`) on harvests, per-key throttle
  (120 req/min by default, configurable via `API_THROTTLE_PER_MINUTE`).
- **Key scoping** — `cp_` + 8-hex prefix + 32-hex secret; only SHA-256 hash
  stored. Key bound to a cooperative → that cooperative only. Unbound
  (citywide) → all cooperatives. Pending records never returned. The
  cooperative registry route refuses scoped keys (403).
- **Auth** — `Authorization: Bearer <token>` or `X-API-Key: <token>`.
- **Key management** — signed-in staff issue, rotate and revoke keys at
  `/api/keys/`. Rotation retires the old token and issues a replacement with the
  same name and scope in one transaction; the new token is shown once. The
  shell equivalent is `issue_api_key`.
- **Docs** — `/api/docs/` public reference with endpoint tables, error codes,
  example responses. Linked from the footer and the About page.

### Access & roles
| Role | Scope |
|------|-------|
| `admin` / `analyst` | Citywide (all cooperatives) |
| `officer` | Assigned cooperative only (forms, queue, dashboard, exports) |
| `agency` | Read-only citywide (market board, reports) |
| `superuser` | Django admin + citywide |

- Per-cooperative scoping enforced in views, forms (farm/cooperative pickers
  shrink to the officer's own), exports (filename carries the cooperative),
  sidebar badge, and the API. An officer posting another cooperative's record
  id gets a 404, not a write. An officer with no cooperative assigned is left
  unscoped rather than shown an empty application.

### UI / UX
- **Tailwind CDN + Chart.js + GSAP** — no build step.
- **Floating pill nav** — sticky, glassmorphism; the market chip is a native
  `<details>`, so it opens without JavaScript.
- **Dark mode** — `prefers-color-scheme` + localStorage toggle, applied before
  paint (no flash).
- **Responsive** — verified at 320, 375, 414, 768, 960, 1152 and 1280; zero
  horizontal-overflow failures across the 16 main routes.
- **Accessibility** — WCAG 2.1 AA target: skip link, visible focus rings
  (`--ring`), `aria-expanded` on all collapsibles, screen-reader lists beside
  both 3D charts, keyboard-only pass on twelve surfaces.
- **Landing page** — `/` serves the public landing to visitors and the
  dashboard to signed-in users, so existing dashboard links keep working.
- **About page** — standalone public page (`/about/`): frosted-glass hero card,
  six "what the web app does" cards, project facts, source links.
- **Admin** — sticky-header change lists with in-place scrolling, off-canvas
  sidebar below 768px.

---

## Quick start

```bash
cd cocopulse-web
python -m venv .venv
.venv\Scripts\activate            # Windows
pip install -r requirements.txt

python manage.py migrate
python manage.py seed_demo        # demo data + logins
python manage.py runserver
```

Open **http://127.0.0.1:8000/** and sign in.

### Demo logins

| Username | Password | Role |
|---|---|---|
| `admin` | `admin123` | Administrator / Analyst (also Django superuser) |
| `officer` | `officer123` | Cooperative Officer (Badas Coconut Farmers Cooperative) |
| `officer2` | `officer123` | Cooperative Officer (Dahican Coconut Farmers Cooperative) |
| `agency` | `agency123` | Agency / Buyer (read-only citywide) |

### One-command launcher (Windows)

```powershell
.\scripts\open-web-app.ps1
```

Handles the venv, dependencies, migrations, seed data and browser launch. Add
`-Port 8001` if 8000 is already taken.

---

## CSV / XLSX import formats (six datasets)

One import page, dataset chosen from a dropdown. Every dataset offers a
downloadable header-only template in CSV or XLSX. Column names are
case-insensitive and a set of aliases is accepted.

**Harvest** — `farm_id, date, volume_kg, variety` (variety optional, defaults
to Mature)
```
farm_id,date,volume_kg,variety
1,2026-01-15,420.50,Mature
```

**Copra prices** — `cooperative_id, date, grade, price_per_kg, buyer`
(grade optional, defaults to Copra Grade 1)
```
cooperative_id,date,grade,price_per_kg,buyer
1,2026-01-15,Copra Grade 1,48.50,Mati Copra Traders
```

**Tree condition** — `farm_id, date, condition, pest_notes`
```
farm_id,date,condition,pest_notes
1,2026-01-20,Healthy,
```

**Weather notes** — `barangay, date, rainfall_mm, notes`
```
barangay,date,rainfall_mm,notes
Central,2026-01-15,12.40,Afternoon showers
```

**Farmers** — `cooperative_id, name, contact, consent_given` (goes straight to
the registry; not queued)
```
cooperative_id,name,contact,consent_given
1,Maria Santos,0917 555 0142,yes
```

**Farms** — `farmer_id, barangay, area_ha, tree_age_years` (goes straight to
the registry; not queued)
```
farmer_id,barangay,area_ha,tree_age_years
1,Central,2.50,12
```

Harvest, price, tree and weather rows enter the validation queue; farmer and
farm rows create registry entries directly.

---

## API usage

Staff can issue, rotate and revoke keys from the browser at `/api/keys/` —
the token is shown **once** and only its hash is stored. The shell equivalent:

```bash
# Cooperative-scoped key
python manage.py issue_api_key --name "Mati coop field app" --cooperative 1

# Citywide key
python manage.py issue_api_key --name "PCA intake script" --citywide
```

```bash
curl -H "Authorization: Bearer <token>" http://127.0.0.1:8000/api/v1/market/
curl -H "X-API-Key: <token>"           http://127.0.0.1:8000/api/v1/kpis/
```

- Scoped key → only that cooperative's approved records.
- Citywide key → all cooperatives.
- Pending records are never returned.
- List routes take `limit` (default 50, max 200) and `offset`.
- Harvests also take `from=YYYY-MM-DD` and `to=YYYY-MM-DD`.
- Throttle: 120 requests/minute per key by default. The counter lives in
  Django's cache, so with multiple worker processes each process counts
  separately — a known limitation for multi-worker deployment.
- Errors are JSON (`{"error": {"code": ..., "message": ...}}`) — never HTML.
- `/api/docs/` documents every endpoint, parameter and error code.

`seed_demo` prints two fixed demo keys for local use — **revoke them before
any real deployment**.

---

## Tests

```bash
python manage.py test          # 87 tests, ~60s on SQLite
```

Coverage by area:

| Area | What is covered |
|------|-----------------|
| `analytics/tests.py` (10) | Market board: latest and previous quote per buyer, change, single-quote buyer, pending quotes excluded, scoped and citywide tallies, buyer-name matching, anonymous redirect, 405 on POST |
| `api/tests.py` (47) | Key shapes and hashing, missing/malformed/unknown/revoked keys, both auth headers, cooperative and citywide scope on every route, 403 on the registry for scoped keys, paging bounds, bad parameters, 429, per-key counters, CSRF-exempt POST, and the staff key pages (issue, rotate, revoke, one-time token, 403 for non-staff) |
| `accounts/tests.py` (16) | Analyst, two officers, unassigned officer and superuser across all scoped surfaces |
| `collection/tests.py` (14) | SMS outbox: provider contract, sent/failed outcomes, idempotency, JSONL file output, unknown provider, the send view (POST only, scoping, non-SMS refusal, already-sent) and the command (dry run, batch, empty) |
| Other apps | Forms, import validation, queue, reports, registry through the integration surfaces |

CI (`.github/workflows/tests.yml`) runs on every push and PR to `main`:
Python 3.13, `pip install -r requirements.txt`, `manage.py check`,
`makemigrations --check --dry-run`, and the full test suite.

---

## Project layout

```
cocopulse-web/
├─ cocopulse/     project settings, URLs, context processors
├─ accounts/      user profiles, roles, scoping logic
├─ registry/      cooperatives, farmers, farms
├─ collection/    data entry, import, validation queue, advisories
├─ analytics/     pandas services, dashboard, market board, charts
├─ reports/       report models, Excel + PDF export (ReportLab)
├─ api/           read-only JSON API: auth, views, serializers, docs
├─ templates/     Tailwind + Chart.js + GSAP pages
├─ static/
│  ├─ css/        app.css, landing.css (design tokens in :root)
│  ├─ js/         motion, effects, scene3d, market, nav-market, theme,
│  │              charts, import
│  └─ img/        charts, hero, team, icons
└─ manage.py
```

### Key modules

| Module | Responsibility |
|--------|----------------|
| `accounts/scoping.py` | The single per-cooperative scoping rule |
| `analytics/services.py` | `monthly_production()`, price and yield aggregations, market board |
| `collection/importer.py` | `DATASETS` (six schemas), per-row validation, templates |
| `reports/pdf.py` | ReportLab builders for the yield and price PDFs |
| `api/auth.py` | Key parsing, auth headers, throttle |
| `api/key_views.py` | Staff key management: issue, rotate, revoke |
| `api/views.py` | Eight read-only endpoints, paging, error envelope |
| `cocopulse/views.py` | `season_series()` — 12-month data (with fallback) for the landing 3D chart |

---

## Not yet implemented (known gaps)

| Gap | Status | Notes |
|-----|--------|-------|
| **Live SMS gateway** | Interface shipped | Advisories dispatch through a provider (`console` or `file` out of the box). A real gateway is one `SMSProvider` subclass plus `SMS_PROVIDER=<name>` in the environment. |
| **External price feed** | None | The market board reads approved `PriceRecord`s only. A scheduled pull or webhook is the natural addition. |
| **PostgreSQL deployment** | Local SQLite only | Django 6.1 requires MySQL ≥ 8.4; the available server is 8.0.44. For MySQL, pin Django 5.2 LTS in a venv. |
| **CI visual / a11y gates** | Manual only | Responsive, theme and keyboard checks are hand-verified, not automated. |
| **Coverage reporting** | Not configured | Tests pass, but there is no `coverage.py` run or badge. |
| **Multi-worker throttle** | Documented limitation | Cache-backed counter is per process. |
| **HEAD/OPTIONS and unicode buyer names** | Untested | The API contract is covered; these edge cases are not. |

---

## Configuration (environment variables)

Defaults keep the local demo working untouched. For any real deployment:

| Variable | Default | Purpose |
|---|---|---|
| `DJANGO_SECRET_KEY` | dev key | Replace before exposure — the default is deliberately insecure |
| `DJANGO_DEBUG` | `1` | Set `0` in production |
| `DJANGO_ALLOWED_HOSTS` | `*` | Comma-separated hostnames in production |
| `SMS_PROVIDER` | `console` | `console` or `file` today; a gateway subclass later |
| `SMS_OUTBOX_PATH` | `cocopulse-web/var/sms-outbox.jsonl` | Where the `file` provider writes |

```powershell
$env:DJANGO_DEBUG = "0"
$env:DJANGO_SECRET_KEY = "<generated>"
$env:DJANGO_ALLOWED_HOSTS = "cocopulse.example.org"
```

## Requirements

```
Django>=5.2,<6.0
pandas>=2.0
openpyxl>=3.1
reportlab>=4.0
```

Python 3.11+ (tested on 3.13). Requirements pin Django to the 5.2 LTS line:
it installs cleanly and it is the version that still supports MySQL 8.0
(Django 6.1 requires MySQL 8.4+). A machine already running Django 6.x can
still run the suite; the pin governs fresh installs and CI.

---

## Related documents (repository root)

- `TODO.md` — backlog and the testing log
- `RUNBOOK.md` — deployment, remote access and troubleshooting notes
- `CocoPulse Web System Design.md` — architecture notes
- `cocopulse_erd.png`, `cocopulse_system_architecture.png` — diagrams
- `scripts/open-web-app.ps1` — Windows launcher
- `.github/workflows/tests.yml` — CI
- `docs/dashboard.png` — the dashboard screenshot above

---

## Academic context

This prototype supports the research proposal **"CocoPulse Analytics: Coconut
Yield and Copra Price Analytics for Mati City Cooperatives"** (ITP 131, 2026).
The code is the author's original work for the capstone. The research paper
(guide format) lives in the repository root as `CocoPulse Analytics Research
Proposal (Guide Format).docx` and `.pdf`.
