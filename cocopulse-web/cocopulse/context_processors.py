from accounts.scoping import cooperative_for, narrow
from collection.models import HarvestRecord, PriceRecord


def pending_counts(request):
    """Sidebar badge and the scope chip: what waits for review, and for whom.

    The count follows the same cooperative rule as the queue itself, so the
    badge never advertises work the signed-in officer cannot open.
    """
    user = getattr(request, "user", None)
    if not user or not user.is_authenticated:
        return {"pending_count": 0, "scope_cooperative": None}

    cooperative = cooperative_for(user)
    harvests = narrow(
        HarvestRecord.objects.filter(status="pending"),
        cooperative,
        "farm__farmer__cooperative",
    )
    prices = narrow(
        PriceRecord.objects.filter(status="pending"), cooperative, "cooperative"
    )
    return {
        "pending_count": harvests.count() + prices.count(),
        "scope_cooperative": cooperative,
    }
