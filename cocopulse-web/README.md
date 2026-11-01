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
- Reports: Excel export (yield, prices)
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

## Project layout

```
cocopulse-web/
├─ cocopulse/     project settings and URLs
├─ accounts/      user profiles and roles
├─ registry/      cooperatives, farmers, farms
├─ collection/    data entry, import, validation, advisories
├─ analytics/     pandas computations, dashboard, charts
├─ reports/       report records and Excel export
└─ templates/     Tailwind + Chart.js pages
```

## Not yet implemented

- SMS dispatch (stubbed) and PDF reports (Excel is implemented)
- PostgreSQL (uses SQLite locally)
- Fine-grained per-cooperative data filtering
