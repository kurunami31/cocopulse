from django.contrib.auth.decorators import login_required
from django.shortcuts import render


def custom_404(request, exception=None):
    return render(request, "404.html", status=404)


TEAM = [
    {
        "slug": "christopher",
        "photo": "img/team/christopher.jpg",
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
        "photo": "img/team/kenth.jpg",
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
        "photo": "img/team/maria.jpg",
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


def landing(request):
    """Public entry page for visitors who are not signed in."""
    return render(
        request,
        "landing.html",
        {"stages": STAGES, "audience": AUDIENCE, "is_landing": True},
    )


def home(request):
    """`/` shows the landing to visitors and the dashboard to signed-in users,
    so existing links to the dashboard keep working unchanged."""
    if request.user.is_authenticated:
        from analytics.views import dashboard

        return dashboard(request)
    return landing(request)
