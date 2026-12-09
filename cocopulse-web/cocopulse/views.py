from decimal import Decimal, ROUND_HALF_UP

from django.contrib.auth.decorators import login_required
from django.shortcuts import render


def custom_404(request, exception=None):
    return render(request, "404.html", status=404)


TEAM = [
    {
        "slug": "christopher",
        "photo": "img/team/christopher.png",
        "name": "Christopher Lyod B. Mercado",
        "role": "Head / Lead Project Developer",
        "focus": "Architecture · Backend · Analytics",
        "bio": (
            "Leads the project end to end. Designed the CocoPulse service model and the "
            "five-stage data pipeline, built the Django application, the analytics engine "
            "and the reporting layer, and holds the technical decisions across the stack."
        ),
    },
    {
        "slug": "kenth",
        "photo": "img/team/kenth.png",
        "name": "Kenth Justine B. Sumalinab",
        "role": "Assistant Developer & Researcher",
        "focus": "Modules · Data gathering · Validation",
        "bio": (
            "Supports development across the registry, collection and reporting modules. "
            "Leads the literature review and field data gathering for the coconut and copra "
            "context of Mati City, and helps validate the analytics against real records."
        ),
    },
    {
        "slug": "maria",
        "photo": "img/team/maria.png",
        "name": "Maria Stefani Celine A. Dela Salde",
        "role": "UI/UX, Tester & Researcher",
        "focus": "Design system · Testing · Privacy",
        "bio": (
            "Owns the interface design and usability of the system, from the design system "
            "and navigation to the mobile experience. Runs testing and validation across "
            "light and dark themes, and researches farmer data practices and privacy."
        ),
    },
]

APP = [
    (
        "Dashboard",
        "Yield per hectare, copra price movement, rainfall and seasonal output in one "
        "scoped view, with the live market board at the top.",
    ),
    (
        "Live market board",
        "Approved buyer quotes side by side, refreshed every minute with each buyer's "
        "latest price, previous quote and the change between them.",
    ),
    (
        "Farm and harvest records",
        "Farms, harvests, tree condition, weather and price entries in one database, each "
        "tied to a barangay and a cooperative.",
    ),
    (
        "Import and validation",
        "CSV or Excel files for six datasets. Rows are checked as they load, duplicates "
        "are flagged, and doubtful entries wait in a validation queue.",
    ),
    (
        "Reports and exports",
        "Excel workbooks and PDF reports built from the same numbers, filtered to the "
        "officer's cooperative and recorded in the audit log.",
    ),
    (
        "Access and accountability",
        "Cooperative officers see their own records; analysts and agency staff see the "
        "citywide picture. Every import, edit and export is logged.",
    ),
]

FACTS = [
    ("Institution", "Davao Oriental State University"),
    ("Program", "BS Information Technology — major in Business Analytics"),
    ("Location", "Mati City, Davao Oriental"),
    ("Stack", "Django · pandas · SQLite · Chart.js · GSAP"),
    ("Privacy", "Data Privacy Act of 2012 (RA 10173)"),
]

STAGES = [
    ("Farm and yield data collection", "Cooperative staff record harvest volumes, tree condition and selling prices through mobile forms."),
    ("Data cleaning and consolidation", "Records are standardised and stored in a single database so barangays can be compared."),
    ("Yield and price analysis", "Yield per hectare, seasonal production and price movement are computed with pandas."),
    ("Advisory and benchmarking", "Farmers receive selling advice and see how their yields compare with neighbouring farms."),
    ("Reporting and dashboard", "Reports and dashboards go to cooperatives, processors and agencies."),
]


def public_market():
    """The citywide board for the public nav. The page still renders if the
    database is empty or a migration has not run yet."""
    try:
        from analytics import services

        board = services.market_board()
    except Exception:  # noqa: BLE001 — the public page must render without a database
        return None
    return board if board and board.get("count") else None


def about(request):
    return render(
        request,
        "about.html",
        {
            "team": TEAM,
            "facts": FACTS,
            "app": APP,
            "stages": STAGES,
            "market": public_market(),
        },
    )


def api_docs(request):
    """The public contract page for the read-only API."""
    from api.views import ENDPOINTS

    sample = (
        'curl -H "Authorization: Bearer cp_1f3c9a7d'
        + '0b5e4c8d9a1f2b3c4d5e6f708192a3b4" \\\n'
        + '     https://your-host/api/v1/market/'
    )
    return render(
        request,
        "api_docs.html",
        {
            "endpoints": ENDPOINTS,
            "sample": sample,
            "market": public_market(),
            "is_landing": False,
        },
    )


@login_required
def profile(request):
    """Account page. Deliberately separate from the theme control."""
    return render(request, "profile.html")


def privacy_policy(request):
    """Privacy Policy page."""
    return render(request, "privacy_policy.html")


def terms_of_use(request):
    """Terms of Use page."""
    return render(request, "terms_of_use.html")


def data_privacy_notice(request):
    """Data Privacy Notice page."""
    return render(request, "data_privacy_notice.html")


def contact_support(request):
    """Contact Support page."""
    return render(request, "contact_support.html")


AUDIENCE = [
    ("Cooperative officers", "Encode harvest and price records during normal collection visits, then review what the numbers show."),
    ("Farmers", "Receive short, plain advisories by text on when to sell and which farms need replanting first."),
    ("Buyers and processors", "See supply patterns across the season instead of pricing blind."),
    ("PCA and the City Agriculture Office", "Get farm-level data that matches what the province reports nationally."),
]

# Shown on the landing page when the database has no approved records yet, so
# the public page never renders an empty chart.
FALLBACK_SEASON = [
    ("2025-11", 9200), ("2025-12", 18400), ("2026-01", 10300), ("2026-02", 15800),
    ("2026-03", 9300), ("2026-04", 8400), ("2026-05", 8300), ("2026-06", 8900),
    ("2026-07", 8800), ("2026-08", 9100), ("2026-09", 10100), ("2026-10", 9600),
]

MONTH_NAMES = [
    "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
]


def season_series():
    """The last twelve months of approved volume, shaped for the 3D landing chart."""
    rows = []
    try:
        from analytics import services

        frame = services.monthly_production()
        if frame is not None and len(frame):
            rows = [
                {"key": str(r["month"]), "kg": float(r["total_kg"])}
                for _, r in frame.iterrows()
            ][-12:]
    except Exception:  # noqa: BLE001 — the public page must render without a database
        rows = []

    if not rows:
        rows = [{"key": key, "kg": float(kg)} for key, kg in FALLBACK_SEASON]

    peak = max(r["kg"] for r in rows) or 1.0
    for row in rows:
        try:
            year, month = row["key"].split("-")
            row["label"] = MONTH_NAMES[int(month) - 1]
            row["year"] = year
        except (ValueError, IndexError):
            row["label"] = row["key"]
            row["year"] = ""
        row["kg_label"] = f"{row['kg']:,.0f}"
        # 6% floor keeps a quiet month visible instead of a flat line
        row["pct"] = round(max(row["kg"] / peak, 0.06) * 100, 1)
        row["peak"] = row["kg"] == peak

    total = sum(r["kg"] for r in rows)
    # Match the dashboard, which formats through floatformat:0 (half up).
    total_label = f"{Decimal(str(total)).quantize(Decimal('1'), rounding=ROUND_HALF_UP):,}"

    return {
        "season": rows,
        "season_peak": next((r for r in rows if r["peak"]), rows[-1]),
        "season_last": rows[-1],
        "season_total": total,
        "season_total_label": total_label,
        "season_months": len(rows),
    }


def landing(request):
    """Public entry page for visitors who are not signed in."""
    context = {"stages": STAGES, "audience": AUDIENCE, "is_landing": True, "market": public_market()}
    context.update(season_series())
    return render(request, "landing.html", context)


def home(request):
    """`/` shows the landing to visitors and the dashboard to signed-in users,
    so existing links to the dashboard keep working unchanged."""
    if request.user.is_authenticated:
        from analytics.views import dashboard

        return dashboard(request)
    return landing(request)
