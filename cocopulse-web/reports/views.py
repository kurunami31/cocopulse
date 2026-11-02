import openpyxl
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import render
from django.utils import timezone
from django.utils.formats import date_format
from django.utils.text import slugify

from accounts.scoping import cooperative_for
from analytics import services
from registry.models import Farm

from . import pdf
from .models import Report


@login_required
def report_list(request):
    """Only the export log this user is allowed to see.

    An officer's list is their cooperative's own history; the citywide view
    keeps everything. Without this the log quietly leaked other
    cooperatives' activity even though the exports themselves were scoped.
    """
    reports = Report.objects.all()
    cooperative = cooperative_for(request.user)
    if cooperative is not None:
        reports = reports.filter(cooperative=cooperative)
    return render(request, "reports/list.html", {"reports": reports[:50]})


def _xlsx_response(workbook, filename):
    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    workbook.save(response)
    return response


def _pdf_response(data, filename):
    # inline would open in the browser tab; a cooperative officer forwarding the
    # file to an agency expects a download they can attach.
    response = HttpResponse(data, content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response


def _report_name(kind, cooperative, ext="xlsx"):
    """A scoped export says whose numbers it holds, right in the filename."""
    if cooperative is None:
        return f"cocopulse_{kind}_report.{ext}"
    return f"cocopulse_{kind}_{slugify(cooperative.name)}.{ext}"


def _scope_label(cooperative):
    if cooperative is None:
        return None
    # The cooperative name usually carries the barangay already; repeat it only
    # when it does not, so the header never reads "Badas … · Badas".
    if cooperative.barangay and cooperative.barangay.lower() not in cooperative.name.lower():
        return f"{cooperative.name} · {cooperative.barangay}"
    return cooperative.name


def _generated_by(user):
    return user.get_full_name().strip() or user.get_username()


def _generated_on():
    return date_format(timezone.localdate(), "j F Y")


def _log(report_type, cooperative, user):
    Report.objects.create(
        report_type=report_type,
        period="all periods",
        cooperative=cooperative,
        generated_by=user,
    )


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
    _log("yield", cooperative, request.user)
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
    _log("price", cooperative, request.user)
    return _xlsx_response(wb, _report_name("price", cooperative))


@login_required
def export_yield_pdf(request):
    cooperative = cooperative_for(request.user)
    rows = services.yield_by_farm(cooperative).to_dict("records")
    farm_ids = [int(r["farm_id"]) for r in rows]
    barangays = dict(Farm.objects.filter(pk__in=farm_ids).values_list("pk", "barangay"))

    data = pdf.yield_report(
        scope=_scope_label(cooperative),
        generated_by=_generated_by(request.user),
        generated_on=_generated_on(),
        rows=rows,
        barangays=barangays,
    )
    _log("yield", cooperative, request.user)
    return _pdf_response(data, _report_name("yield", cooperative, ext="pdf"))


@login_required
def export_price_pdf(request):
    cooperative = cooperative_for(request.user)
    trends = services.price_trends(cooperative).to_dict("records")
    buyers = services.price_by_buyer(cooperative).to_dict("records")

    data = pdf.price_report(
        scope=_scope_label(cooperative),
        generated_by=_generated_by(request.user),
        generated_on=_generated_on(),
        trends=trends,
        buyers=buyers,
    )
    _log("price", cooperative, request.user)
    return _pdf_response(data, _report_name("price", cooperative, ext="pdf"))
