import pandas as pd
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from .forms import AdvisoryForm, HarvestForm, PriceForm, TreeConditionForm
from .models import Advisory, HarvestRecord, PriceRecord


@login_required
def harvest_create(request):
    form = HarvestForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Harvest record saved and queued for validation.")
        return redirect("collection:queue")
    return render(request, "collection/form.html", {"form": form, "title": "Record Harvest"})


@login_required
def price_create(request):
    form = PriceForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Price record saved and queued for validation.")
        return redirect("collection:queue")
    return render(request, "collection/form.html", {"form": form, "title": "Record Copra Price"})


@login_required
def tree_create(request):
    form = TreeConditionForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Tree-condition record saved and queued for validation.")
        return redirect("collection:queue")
    return render(request, "collection/form.html", {"form": form, "title": "Record Tree Condition"})


@login_required
def advisory_create(request):
    form = AdvisoryForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        messages.success(request, "Advisory saved as draft. (SMS dispatch is stubbed.)")
        form.save()
        return redirect("collection:advisories")
    return render(request, "collection/form.html", {"form": form, "title": "Compose Advisory"})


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
def import_csv(request):
    if request.method == "POST" and request.FILES.get("file"):
        created = 0
        try:
            df = pd.read_csv(request.FILES["file"])
        except Exception as exc:  # noqa: BLE001
            messages.error(request, f"Could not read the file: {exc}")
            return redirect("collection:import")
        for _, row in df.iterrows():
            try:
                HarvestRecord.objects.create(
                    farm_id=int(row["farm_id"]),
                    date=row["date"],
                    volume_kg=float(row["volume_kg"]),
                    variety=str(row.get("variety", "Mature")),
                )
                created += 1
            except Exception:  # noqa: BLE001
                continue
        messages.success(request, f"Imported {created} harvest record(s) from the file.")
        return redirect("collection:queue")
    return render(request, "collection/import.html")
