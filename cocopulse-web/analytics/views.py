from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from . import services


@login_required
def dashboard(request):
    return render(
        request,
        "dashboard.html",
        {
            "kpis": services.kpis(),
            "production": services.monthly_production().to_dict("records"),
            "price": services.price_trends().to_dict("records"),
        },
    )


@login_required
def yield_analysis(request):
    df = services.yield_by_farm()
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
    trends = services.price_trends().to_dict("records")
    buyers = services.price_by_buyer().to_dict("records")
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
    df = services.benchmarking()
    return render(
        request,
        "analytics/benchmarking.html",
        {"rows": df.to_dict("records")},
    )
