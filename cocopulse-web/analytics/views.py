from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_GET

from accounts.permissions import dashboard_template, role_for
from accounts.scoping import cooperative_for

from . import services


@login_required
def dashboard(request):
    """One URL, three workspaces: the template follows the account's role."""
    role = role_for(request.user)
    cooperative = cooperative_for(request.user)
    context = {
        "role": role,
        "kpis": services.kpis(cooperative),
        "production": services.monthly_production(cooperative).to_dict("records"),
        "price": services.price_trends(cooperative).to_dict("records"),
        "market": services.market_board(cooperative),
    }
    if role == "admin":
        # The analyst scans the citywide spread, not one cooperative.
        farms = services.yield_by_farm(cooperative).to_dict("records")
        context["top_farms"] = farms[:5]
        context["bottom_farms"] = list(reversed(farms[-5:]))
    elif role == "agency":
        context["coops"] = services.cooperative_comparison()
    return render(request, dashboard_template(request.user), context)


@login_required
@require_GET
def market_live(request):
    """The market board as JSON. Same scope rule as the dashboard beside it."""
    cooperative = cooperative_for(request.user)
    return JsonResponse(services.market_board(cooperative))


@login_required
def yield_analysis(request):
    cooperative = cooperative_for(request.user)
    df = services.yield_by_farm(cooperative)
    rows = df.to_dict("records")
    return render(
        request,
        "analytics/yield.html",
        {
            "rows": rows,
            "labels": [f"Farm {int(r['farm_id'])}" for r in rows],
            "values": [round(float(r["yield_per_ha"]), 2) for r in rows],
        },
    )


@login_required
def price_trends(request):
    cooperative = cooperative_for(request.user)
    trends = services.price_trends(cooperative).to_dict("records")
    buyers = services.price_by_buyer(cooperative).to_dict("records")
    return render(
        request,
        "analytics/prices.html",
        {
            "trends": trends,
            "buyers": buyers,
            "labels": [r["month"] for r in trends],
            "values": [round(float(r["avg_price"]), 2) for r in trends],
        },
    )


@login_required
def benchmarking(request):
    cooperative = cooperative_for(request.user)
    df = services.benchmarking(cooperative)
    return render(
        request,
        "analytics/benchmarking.html",
        {"rows": df.to_dict("records")},
    )
