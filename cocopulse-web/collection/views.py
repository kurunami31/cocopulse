from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render

from accounts.permissions import require_roles
from accounts.scoping import cooperative_for, narrow

from . import importer, messaging
from .forms import AdvisoryForm, HarvestForm, PriceForm, TreeConditionForm
from .models import Advisory, HarvestRecord, PriceRecord


@login_required
@require_roles("admin", "officer")
def harvest_create(request):
    cooperative = cooperative_for(request.user)
    form = HarvestForm(request.POST or None, cooperative=cooperative)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Harvest record saved and queued for validation.")
        return redirect("collection:queue")
    return render(request, "collection/form.html", {"form": form, "title": "Record harvest"})


@login_required
@require_roles("admin", "officer")
def price_create(request):
    cooperative = cooperative_for(request.user)
    form = PriceForm(request.POST or None, cooperative=cooperative)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Price record saved and queued for validation.")
        return redirect("collection:queue")
    return render(request, "collection/form.html", {"form": form, "title": "Record copra price"})


@login_required
@require_roles("admin", "officer")
def tree_create(request):
    cooperative = cooperative_for(request.user)
    form = TreeConditionForm(request.POST or None, cooperative=cooperative)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Tree-condition record saved and queued for validation.")
        return redirect("collection:queue")
    return render(request, "collection/form.html", {"form": form, "title": "Record tree condition"})


@login_required
@require_roles("admin", "officer")
def advisory_create(request):
    cooperative = cooperative_for(request.user)
    form = AdvisoryForm(request.POST or None, cooperative=cooperative)
    if request.method == "POST" and form.is_valid():
        messages.success(
            request, "Advisory saved as draft. Send it from the advisories list."
        )
        form.save()
        return redirect("collection:advisories")
    return render(request, "collection/form.html", {"form": form, "title": "Compose advisory"})


@login_required
@require_roles("admin", "officer")
def advisory_send(request, pk):
    """Dispatch one draft advisory and report what the provider returned."""
    if request.method != "POST":
        return redirect("collection:advisories")
    cooperative = cooperative_for(request.user)
    advisory = get_object_or_404(
        narrow(Advisory.objects.all(), cooperative, "cooperative"), pk=pk
    )
    if advisory.channel != "SMS":
        messages.error(request, "Only SMS advisories can be dispatched.")
    elif advisory.status == "sent":
        messages.info(request, f"Advisory #{pk} was already sent.")
    else:
        messaging.dispatch(advisory)
        if advisory.status == "sent":
            messages.success(request, f"Advisory #{pk} sent ({advisory.provider_ref}).")
        else:
            messages.error(
                request, f"Advisory #{pk} failed: {advisory.error or 'unknown error'}"
            )
    return redirect("collection:advisories")


@login_required
@require_roles("admin", "officer")
def advisories(request):
    cooperative = cooperative_for(request.user)
    rows = narrow(Advisory.objects.all(), cooperative, "cooperative")
    return render(request, "collection/advisories.html", {"advisories": rows[:50]})


@login_required
@require_roles("admin", "officer")
def queue(request):
    cooperative = cooperative_for(request.user)
    harvests = narrow(
        HarvestRecord.objects.filter(status="pending"),
        cooperative,
        "farm__farmer__cooperative",
    )
    prices = narrow(
        PriceRecord.objects.filter(status="pending"), cooperative, "cooperative"
    )
    return render(
        request,
        "collection/queue.html",
        {"harvests": harvests[:50], "prices": prices[:50]},
    )


@login_required
@require_roles("admin", "officer")
def set_status(request, kind, pk, status):
    if request.method != "POST":
        return redirect("collection:queue")
    spec = {
        "harvest": (HarvestRecord, "farm__farmer__cooperative"),
        "price": (PriceRecord, "cooperative"),
    }.get(kind)
    if spec is None or status not in {"approved", "rejected", "pending"}:
        messages.error(request, "Invalid action.")
        return redirect("collection:queue")
    model, lookup = spec
    cooperative = cooperative_for(request.user)
    # Scoping lives in the lookup, so another cooperative's id is a 404 rather
    # than a rejected action — the record simply is not in this user's queue.
    obj = get_object_or_404(narrow(model.objects.all(), cooperative, lookup), pk=pk)
    obj.status = status
    obj.save()
    messages.success(request, f"Record #{pk} marked as {status}.")
    return redirect("collection:queue")


@login_required
@require_roles("admin", "officer")
def import_data(request):
    """Import harvest / price / tree / weather / registry rows from CSV or XLSX.

    The whole file is validated row by row and every skipped row is reported
    with its spreadsheet line number, so a user can fix three cells and
    re-upload rather than hunting for what went wrong.
    """
    kind = request.POST.get("kind") or request.GET.get("kind") or importer.DEFAULT_KIND
    if kind not in importer.DATASETS:
        kind = importer.DEFAULT_KIND

    cooperative = cooperative_for(request.user)
    result = None
    if request.method == "POST":
        upload = request.FILES.get("file")
        if not upload:
            messages.error(request, "Choose a .csv or .xlsx file first.")
        else:
            try:
                result = importer.run(kind, upload, cooperative=cooperative)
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
            "scope_cooperative": cooperative,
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
