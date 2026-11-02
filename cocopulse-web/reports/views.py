import openpyxl
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import render
from django.utils.text import slugify

from accounts.scoping import cooperative_for
from analytics import services
from .models import Report


@login_required
def report_list(request):
    return render(request, "reports/list.html", {"reports": Report.objects.all()[:50]})


def _xlsx_response(workbook, filename):
    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    workbook.save(response)
    return response


def _report_name(kind, cooperative):
    """A scoped export says whose numbers it holds, right in the filename."""
    if cooperative is None:
        return f"cocopulse_{kind}_report.xlsx"
    return f"cocopulse_{kind}_{slugify(cooperative.name)}.xlsx"


@login_required
def export_yield_excel(request):
    cooperative = cooperative_for(request.user)
    df = services.yield_by_farm(cooperative)
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Yield per Farm"
    ws.append(["Farm ID", "Area (ha)", "Total (kg)", "Yield per ha (kg/ha)"])
    for _, r in df.iterrows():
        ws.append([int(r.farm_id), float(r.area_ha), float(r.total_kg), round(float(r.yield_per_ha), 2)])
    Report.objects.create(report_type="yield", period="all periods", generated_by=request.user)
    return _xlsx_response(wb, _report_name("yield", cooperative))


@login_required
def export_price_excel(request):
    cooperative = cooperative_for(request.user)
    df = services.price_trends(cooperative)
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Copra Price Trends"
    ws.append(["Month", "Average price per kg (PHP)"])
    for _, r in df.iterrows():
        ws.append([r.month, round(float(r.avg_price), 2)])
    Report.objects.create(report_type="price", period="all periods", generated_by=request.user)
    return _xlsx_response(wb, _report_name("price", cooperative))
