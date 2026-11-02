from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render

from . import importer
from .forms import AdvisoryForm, HarvestForm, PriceForm, TreeConditionForm
from .models import Advisory, HarvestRecord, PriceRecord


@login_required
def harvest_create(request):
    form = HarvestForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Harvest record saved and queued for validation.")
        return redirect("collection:queue")
    return render(request, "collection/form.html", {"form": form, "title": "Record harvest"})


@login_required
def price_create(request):
    form = PriceForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Price record saved and queued for validation.")
        return redirect("collection:queue")
    return render(request, "collection/form.html", {"form": form, "title": "Record copra price"})


@login_required
def tree_create(request):
    form = TreeConditionForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Tree-condition record saved and queued for validation.")
        return redirect("collection:queue")
    return render(request, "collection/form.html", {"form": form, "title": "Record tree condition"})


@login_required
def advisory_create(request):
    form = AdvisoryForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        messages.success(request, "Advisory saved as draft. (SMS dispatch is stubbed.)")
        form.save()
        return redirect("collection:advisories")
    return render(request, "collection/form.html", {"form": form, "title": "Compose advisory"})


@login_required
def advisories(request):
    return render(request, "collection/advisories.html", {"advisories": Advisory.objects.all()[:50]})


@login_required
def queue(request):
    return render(
        request,
        "collection/queue.html",
        {
            "harvests": HarvestRecord.objects.filter(status="pending")[:50],
            "prices": PriceRecord.objects.filter(status="pending")[:50],
        },
    )


@login_required
def set_status(request, kind, pk, status):
    if request.method != "POST":
        return redirect("collection:queue")
    model = {"harvest": HarvestRecord, "price": PriceRecord}.get(kind)
    if model is None or status not in {"approved", "rejected", "pending"}:
        messages.error(request, "Invalid action.")
        return redirect("collection:queue")
    obj = get_object_or_404(model, pk=pk)
    obj.status = status
    obj.save()
    messages.success(request, f"Record #{pk} marked as {status}.")
    return redirect("collection:queue")


@login_required
def import_data(request):
    """Import harvest / price / tree / weather / registry rows from CSV or XLSX.

    The whole file is validated row by row and every skipped row is reported
    with its spreadsheet line number, so a user can fix three cells and
    re-upload rather than hunting for what went wrong.
    """
    kind = request.POST.get("kind") or request.GET.get("kind") or importer.DEFAULT_KIND
    if kind not in importer.DATASETS:
        kind = importer.DEFAULT_KIND

    result = None
    if request.method == "POST":
        upload = request.FILES.get("file")
        if not upload:
            messages.error(request, "Choose a .csv or .xlsx file first.")
        else:
            try:
                result = importer.run(kind, upload)
            except importer.FileError as exc:
                messages.error(request, str(exc))
            else:
                label = importer.DATASETS[kind]["verb"]
                queued = importer.DATASETS[kind]["queue"]
                if result.created and not result.skipped:
                    tail = (
                        "all rows entered the validation queue."
                        if queued
                        else "they are in the registry now."
                    )
                    messages.success(
                        request, f"Imported {result.created} {label}(s) — {tail}"
                    )
                elif result.created:
                    messages.warning(
                        request,
                        f"Imported {result.created} of {result.total} rows; "
                        f"{result.skipped} were skipped. See the report below.",
                    )
                else:
                    if result.duplicates and not result.failed:
                        messages.warning(
                            request,
                            f"Nothing new — all {result.duplicates} row(s) are already in the database.",
                        )
                    else:
                        messages.error(
                            request, "No rows were imported. See the report below for why."
                        )

    return render(
        request,
        "collection/import.html",
        {
            "kind": kind,
            "dataset": importer.DATASETS[kind],
            "datasets": importer.DATASETS,
            "result": result,
        },
    )


# kept so any old link or bookmark to the original view still resolves
import_csv = import_data


@login_required
def import_template(request):
    """Download a blank, correctly-headed file for the chosen record type."""
    kind = request.GET.get("kind", importer.DEFAULT_KIND)
    if kind not in importer.DATASETS:
        kind = importer.DEFAULT_KIND
    fmt = request.GET.get("fmt", "csv").lower()

    if fmt == "xlsx":
        payload = importer.xlsx_template(kind)
        content_type = (
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
        filename = f"cocopulse_{kind}_template.xlsx"
    else:
        payload = importer.csv_template(kind)
        content_type = "text/csv; charset=utf-8"
        filename = f"cocopulse_{kind}_template.csv"

    response = HttpResponse(payload, content_type=content_type)
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response
