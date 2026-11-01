# CocoPulse Analytics — Web System Design

**Project:** CocoPulse Analytics — A Coconut Yield and Price Analytics Service for Mati City
**Document type:** System design specification (blueprint for the prototype build)
**Status:** Phase 1 — design approved; prototype not yet built
**Date:** November 2026

---

## 1. Purpose

This document specifies the web system that operationalizes the CocoPulse Analytics
service described in the research proposal. It turns the five service stages into a
working web application:

1. Farm and Yield Data Collection
2. Data Cleaning and Consolidation
3. Yield and Price Analysis
4. Advisory and Benchmarking
5. Reporting and Dashboard

It is the reference for Phase 2 (the prototype build).

---

## 2. Technology stack

| Layer | Choice | Why |
|---|---|---|
| Framework | **Django** (Python) | One codebase, built-in auth, ORM, forms, and admin |
| Interactivity | **HTMX** | App-like updates with no separate SPA or build step |
| Styling | **Tailwind CSS** (CDN) | Modern, clean UI without a build pipeline |
| Charts | **Chart.js** | Lightweight interactive charts |
| Analytics | **pandas** | Yield, price, seasonal, and benchmarking computations |
| Database | **SQLite** (local demo) → **PostgreSQL** (later) | Zero-setup locally, easy upgrade path |
| Reports | **openpyxl** (Excel) + ReportLab/WeasyPrint (PDF) | Export reports and agency packages |
| SMS | Stub now; local gateway later (e.g., Semaphore) | Advisories without the cost during the demo |
| Server | Django `runserver` (local) → gunicorn + Tailwind/whitenoise (deploy) | Simple local demo first |

**Design goals:** simple, smart, modern, user-friendly, and capable of the full workflow.

---

## 3. User roles and permissions

| Role | Can do |
|---|---|
| **Administrator / Analyst** | Full access: manage users and cooperatives, import and clean data, run analysis, send advisories, generate reports |
| **Cooperative Officer** | Encode/import data for own cooperative, validate records, view own cooperative dashboard and reports |
| **Agency / Buyer** | Read-only: view aggregated dashboards and download agency reports |
| **Farmer** | No login: receives SMS advisories (a simple public advisory page is optional) |

---

## 4. Functional modules

| # | Module | Responsibilities |
|---|---|---|
| 1 | Authentication and RBAC | Login, account approval, role-based access control |
| 2 | Registry | Cooperatives, farmers, farms (area, tree age, barangay) |
| 3 | Data Collection | Mobile-first entry forms; CSV/Excel import with column mapping |
| 4 | Cleaning and Validation | Standardize units/names, detect duplicates, approval queue, audit trail |
| 5 | Analytics Engine | Yield per hectare, seasonal production index, copra price trends, farm benchmarking, simple forecast |
| 6 | Dashboard | KPI cards and charts (production, prices, comparisons) |
| 7 | Advisory Service | Compose advisories, dispatch via SMS (stubbed), keep history |
| 8 | Reports | Generate PDF/Excel reports; agency-ready aggregated packages |
| 9 | Administration | User/permission management, consent records, audit log, data export, backup |

---

## 5. Data model

| Entity | Key fields | Relationships |
|---|---|---|
| **Cooperative** | Coop_ID (PK), name, barangay, contact, plan, status | has many Farmers, Advisories, Reports, PriceRecords |
| **Farmer** | Farmer_ID (PK), name, contact, Coop_ID (FK), consent_flag | belongs to Cooperative; has many Farms |
| **Farm** | Farm_ID (PK), Farmer_ID (FK), area_ha, tree_age, barangay | belongs to Farmer; has many records |
| **HarvestRecord** | Rec_ID (PK), Farm_ID (FK), date, volume_kg, variety | belongs to Farm |
| **TreeConditionRecord** | Rec_ID (PK), Farm_ID (FK), date, condition, pest_notes | belongs to Farm |
| **WeatherObservation** | Obs_ID (PK), barangay, date, rainfall, notes | by barangay |
| **PriceRecord** | Rec_ID (PK), Coop_ID (FK), date, grade, price_per_kg | belongs to Cooperative |
| **Advisory** | Adv_ID (PK), Coop_ID (FK), message, channel, date_sent, status | belongs to Cooperative |
| **Report** | Rep_ID (PK), Coop_ID (FK), type, period, generated_by | belongs to Cooperative |
| **User** | User_ID (PK), name, email, role, Coop_ID, status | has many AuditLogs |
| **Subscription** | Sub_ID (PK), Coop_ID (FK), plan, amount, period, status | belongs to Cooperative |
| **AuditLog** | Log_ID (PK), User_ID (FK), action, entity, timestamp | belongs to User |

Study the ERD figure (`cocopulse_erd.png`) for the visual model.

---

## 6. Screens

| Screen | Access | Notes |
|---|---|---|
| Login | All | Django auth |
| Dashboard | All roles (scoped) | KPI cards + charts |
| Cooperatives | Admin, Officer (own) | List + detail |
| Farms | Admin, Officer (own) | List + detail with yield history |
| Data Entry | Admin, Officer | Mobile-first; harvest, tree condition, price |
| Import | Admin, Officer | Upload CSV/Excel, map columns, validate |
| Validation Queue | Admin, Officer | Approve/reject cleaned records |
| Yield Analysis | Admin, Officer | Yield/ha, seasonal patterns, comparisons |
| Price Trends | Admin, Officer | Price over time, by grade/buyer |
| Benchmarking | Admin, Officer | Percentile vs similar farms |
| Advisories | Admin | Compose, send (SMS stub), history |
| Reports | Admin, Officer, Agency | Generate, list, download |
| Admin | Admin | Users, roles, consent, audit log |

---

## 7. Analytics logic

- **Yield per hectare** = `sum(volume_kg) / area_ha`
- **Seasonal production index** = monthly volume ÷ average monthly volume
- **Price trend** = monthly average `price_per_kg`, with a moving average
- **Price by buyer/market** = groupby buyer, average price, count
- **Benchmarking** = percentile of a farm's yield among farms of similar tree age and barangay
- **Replanting priority score** = weighted combination of tree age and yield decline
- **Simple forecast** = moving average or linear regression (pandas)

All computations run in a `analytics` app using pandas, exposed as a service layer
so the same logic powers dashboards, reports, and (optionally) a REST API.

---

## 8. Security and privacy (RA 10173)

- Role-based access control on every view and query.
- Per-farmer **consent** recorded before data is stored.
- **Aggregation** for agency/buyer views; no individual farm exposed externally.
- Passwords hashed (Django default), CSRF protection, secure session settings.
- **Audit log** of sensitive actions (imports, edits, exports).
- Backup and data-retention policy documented at deploy time.

---

## 9. Development plan (agile, short iterations)

| Iteration | Deliverable |
|---|---|
| **Sprint 1** | Project scaffold, models + migrations, admin, auth and roles, seed data |
| **Sprint 2** | Registry + mobile-first data entry + CSV/Excel import |
| **Sprint 3** | Cleaning/validation queue + analytics engine (pandas) |
| **Sprint 4** | Chart.js dashboard (yield, price trends, benchmarking) |
| **Sprint 5** | Advisories (SMS stub) + PDF/Excel report export |
| **Sprint 6** | Polish, permissions hardening, demo data, walkthrough |

Each sprint ends with a short review against the success metrics in Chapter V of the proposal.

---

## 10. Local setup (Phase 2, for reference)

```bash
# create the project
mkdir cocopulse-web && cd cocopulse-web
python -m venv .venv
.venv\Scripts\activate            # Windows
pip install django pandas openpyxl requests
django-admin startproject cocopulse .
python manage.py startapp accounts
python manage.py startapp registry
python manage.py startapp collection
python manage.py startapp analytics
python manage.py startapp reports
python manage.py migrate
python manage.py runserver
```

Suggested repository layout:

```
cocopulse-web/
├─ cocopulse/            # project settings, urls
├─ accounts/             # users, roles, consent
├─ registry/             # cooperatives, farmers, farms
├─ collection/           # data entry, import, cleaning
├─ analytics/            # pandas computations, benchmarking
├─ reports/              # PDF/Excel export
├─ templates/            # shared templates (Tailwind via CDN, HTMX)
├─ static/               # css, js, Chart.js wrappers
├─ fixtures/             # demo seed data
└─ manage.py
```

---

## 11. Deliverables map

| Proposal artifact | File |
|---|---|
| Research proposal (Chapters I–V + References) | `CocoPulse Analytics Research Proposal.docx` |
| Presentation | `CocoPulse Analytics Research Proposal.pptx` |
| Figure 1 — Conceptual framework (IPO) | `cocopulse_ipo_framework.png` |
| Figure 2 — System architecture | `cocopulse_system_architecture.png` |
| Figure 3 — Use-case diagram | `cocopulse_use_case.png` |
| Figure 4 — Entity-relationship diagram | `cocopulse_erd.png` |
| Figure 5 — Gantt chart | `cocopulse_gantt_chart.png` |
| This specification | `CocoPulse Web System Design.md` |
