from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from accounts.scoping import cooperative_for

from . import services


@login_required
def dashboard(request):
    cooperative = cooperative_for(request.user)
    return render(
        request,
        "dashboard.html",
        {
            "kpis": services.kpis(cooperative),
            "production": services.monthly_production(cooperative).to_dict("records"),
            "price": services.price_trends(cooperative).to_dict("records"),
        },
    )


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
