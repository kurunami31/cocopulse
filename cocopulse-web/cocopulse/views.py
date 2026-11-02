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


def about(request):
    return render(
        request,
        "about.html",
        {"team": TEAM, "facts": FACTS, "stages": STAGES},
    )


@login_required
def profile(request):
    """Account page. Deliberately separate from the theme control."""
    return render(request, "profile.html")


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
    context = {"stages": STAGES, "audience": AUDIENCE, "is_landing": True}
    context.update(season_series())
    return render(request, "landing.html", context)


def home(request):
    """`/` shows the landing to visitors and the dashboard to signed-in users,
    so existing links to the dashboard keep working unchanged."""
    if request.user.is_authenticated:
        from analytics.views import dashboard

        return dashboard(request)
    return landing(request)
