# CocoPulse Analytics — Web Prototype

A Django prototype of the CocoPulse Analytics service: coconut yield and copra price
analytics for cooperatives in Mati City.

![Dashboard](docs/dashboard.png)

## Features (MVP)

- Registry of cooperatives, farmers, and farms
- Mobile-friendly data entry (harvest, price, tree condition) + CSV import
- Validation queue (approve/reject cleaned records)
- Analytics engine (pandas): yield per hectare, monthly production, price trends,
  price by buyer, farm benchmarking
- Dashboard with Chart.js charts
- Reports: Excel and PDF export (yield, prices)
- Read-only JSON API (`/api/v1/`) with per-key scoping and a public reference at `/api/docs/`
- Django admin for full data management
- Role-based profiles (admin/analyst, cooperative officer, agency)

## Quick start

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows
pip install -r requirements.txt

python manage.py migrate
python manage.py seed_demo        # demo data + logins

python manage.py runserver
```

Open http://127.0.0.1:8000/ and sign in.

## Demo logins

| Username | Password | Role |
|---|---|---|
| `admin` | `admin123` | Administrator / Analyst (also Django superuser) |
| `officer` | `officer123` | Cooperative Officer |
| `agency` | `agency123` | Agency / Buyer |

## CSV import format

```
farm_id,date,volume_kg,variety
1,2026-01-15,420.5,Mature
```

## API

A read-only JSON API over the same approved records. Issue a key on the server — the
token is printed once and only its hash is stored.

```bash
python manage.py issue_api_key --name "Mati coop field app" --cooperative 1
python manage.py issue_api_key --name "PCA intake script" --citywide

curl -H "Authorization: Bearer <token>" http://127.0.0.1:8000/api/v1/market/
```

A key bound to a cooperative reads only that cooperative; a citywide key reads everything.
Pending records are never returned, list routes take `limit`/`offset`, and `/api/docs/`
documents every endpoint and error code. `seed_demo` prints two fixed demo keys for local
use — revoke them before any real deployment.

## Tests

```bash
python manage.py test          # 62 tests
```

## Project layout

```
cocopulse-web/
├─ cocopulse/     project settings and URLs
├─ accounts/      user profiles and roles
├─ registry/      cooperatives, farmers, farms
├─ collection/    data entry, import, validation, advisories
├─ analytics/     pandas computations, dashboard, charts
├─ reports/       report records and Excel + PDF export
├─ api/           read-only JSON API: keys, scope, docs page
└─ templates/     Tailwind + Chart.js pages
```

## Not yet implemented

- SMS dispatch (still stubbed)
- An external copra price feed (the API serves approved records only)
- PostgreSQL (uses SQLite locally)
