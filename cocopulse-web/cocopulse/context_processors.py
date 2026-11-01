from collection.models import HarvestRecord, PriceRecord


def pending_counts(request):
    """Sidebar badge: how many records wait in the validation queue."""
    if not getattr(request, "user", None) or not request.user.is_authenticated:
        return {"pending_count": 0}
    return {
        "pending_count": HarvestRecord.objects.filter(status="pending").count()
        + PriceRecord.objects.filter(status="pending").count()
    }
