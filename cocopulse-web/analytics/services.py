"""Analytics engine for the CocoPulse service (pandas).

Every function takes an optional ``cooperative``. Pass one and the numbers are
that cooperative's alone; pass ``None`` and they are citywide. The views decide
which one applies through ``accounts.scoping.cooperative_for``.
"""
import pandas as pd
from django.db.models import Avg, Count, Sum
from django.utils import timezone

from accounts.scoping import FARM_PATH, HARVEST_PATH, narrow
from collection.models import HarvestRecord, PriceRecord
from registry.models import Cooperative, Farm, Farmer


def _harvests(cooperative=None, status="approved"):
    return narrow(
        HarvestRecord.objects.filter(status=status), cooperative, HARVEST_PATH
    )


def _prices(cooperative=None, status="approved"):
    return narrow(
        PriceRecord.objects.filter(status=status), cooperative, "cooperative"
    )


def harvest_records(cooperative=None, status="approved"):
    """The harvest queryset behind ``_harvests``, for callers that need to page it.

    The API lists raw rows with ``limit`` and ``offset``, which a DataFrame
    cannot express, so the queryset itself travels.
    """
    return _harvests(cooperative, status)


def kpis(cooperative=None):
    approved = _harvests(cooperative)
    approved_prices = _prices(cooperative)
    return {
        "cooperatives": 1 if cooperative is not None else Cooperative.objects.count(),
        "farmers": narrow(Farmer.objects.all(), cooperative, "cooperative").count(),
        "farms": narrow(Farm.objects.all(), cooperative, FARM_PATH).count(),
        "approved_harvests": approved.count(),
        "pending": _harvests(cooperative, status="pending").count()
        + _prices(cooperative, status="pending").count(),
        "rejected": _harvests(cooperative, status="rejected").count()
        + _prices(cooperative, status="rejected").count(),
        "total_volume_kg": float(approved.aggregate(s=Sum("volume_kg"))["s"] or 0),
        "avg_price": float(approved_prices.aggregate(a=Avg("price_per_kg"))["a"] or 0),
    }


def yield_by_farm(cooperative=None):
    rows = (
        _harvests(cooperative)
        .values("farm_id", "farm__area_ha")
        .annotate(total_kg=Sum("volume_kg"))
    )
    df = pd.DataFrame(list(rows))
    if df.empty:
        return pd.DataFrame(columns=["farm_id", "area_ha", "total_kg", "yield_per_ha"])
    df = df.rename(columns={"farm__area_ha": "area_ha"})
    df["area_ha"] = df["area_ha"].astype(float)
    df["total_kg"] = df["total_kg"].astype(float)
    df["yield_per_ha"] = df.apply(
        lambda r: (r.total_kg / r.area_ha) if r.area_ha else 0.0, axis=1
    )
    return df.sort_values("yield_per_ha", ascending=False).reset_index(drop=True)


def monthly_production(cooperative=None):
    rows = list(_harvests(cooperative).values("date", "volume_kg"))
    df = pd.DataFrame(rows)
    if df.empty:
        return pd.DataFrame(columns=["month", "total_kg"])
    df["date"] = pd.to_datetime(df["date"])
    df["volume_kg"] = df["volume_kg"].astype(float)
    df["month"] = df["date"].dt.strftime("%Y-%m")
    g = (
        df.groupby("month", as_index=False)["volume_kg"]
        .sum()
        .rename(columns={"volume_kg": "total_kg"})
    )
    return g.sort_values("month").reset_index(drop=True)


def price_trends(cooperative=None):
    rows = list(_prices(cooperative).values("date", "price_per_kg"))
    df = pd.DataFrame(rows)
    if df.empty:
        return pd.DataFrame(columns=["month", "avg_price"])
    df["date"] = pd.to_datetime(df["date"])
    df["month"] = df["date"].dt.strftime("%Y-%m")
    df["price_per_kg"] = df["price_per_kg"].astype(float)
    g = (
        df.groupby("month", as_index=False)["price_per_kg"]
        .mean()
        .rename(columns={"price_per_kg": "avg_price"})
    )
    return g.sort_values("month").reset_index(drop=True)


def price_by_buyer(cooperative=None):
    rows = list(_prices(cooperative).values("buyer", "price_per_kg"))
    df = pd.DataFrame(rows)
    if df.empty:
        return pd.DataFrame(columns=["buyer", "avg_price", "records"])
    df["buyer"] = df["buyer"].replace("", "(unspecified)").fillna("(unspecified)")
    df["price_per_kg"] = df["price_per_kg"].astype(float)
    g = (
        df.groupby("buyer", as_index=False)
        .agg(avg_price=("price_per_kg", "mean"), records=("price_per_kg", "count"))
    )
    return g.sort_values("avg_price", ascending=False).reset_index(drop=True)


def market_board(cooperative=None):
    """The latest approved quote from each buyer, and how far it moved.

    There is no external price feed: the board reads what the cooperatives have
    entered and an officer has approved, so a quote can only be as fresh as the
    last validated record. Buyers are matched on a cleaned, case-insensitive
    name so ``Local Trader`` and ``local  trader`` do not appear twice.

    Returns a flat dict so it can travel straight to ``JsonResponse``:
    ``as_of`` is the newest quote date, ``average`` is the mean of the latest
    quotes, and each row carries its own ``previous`` quote and ``change``.
    """
    rows = list(
        _prices(cooperative)
        .values("buyer", "grade", "price_per_kg", "date", "cooperative__name")
        .order_by("buyer", "-date", "-id")
    )

    board = {}
    for row in rows:
        name = " ".join((row["buyer"] or "").split()) or "(unspecified)"
        key = name.casefold()
        price = float(row["price_per_kg"])
        entry = board.get(key)
        if entry is None:
            board[key] = {
                "buyer": name,
                "grade": row["grade"],
                "cooperative": row["cooperative__name"],
                "price": price,
                "date": row["date"],
                "previous": None,
                "previous_date": None,
                "change": None,
                "change_pct": None,
            }
        elif entry["previous"] is None:
            entry["previous"] = price
            entry["previous_date"] = row["date"]
            change = round(entry["price"] - price, 2)
            entry["change"] = change
            entry["change_pct"] = round(change / price * 100, 2) if price else None

    quotes = sorted(
        board.values(),
        key=lambda q: (-q["date"].toordinal(), -q["price"], q["buyer"].casefold()),
    )
    changes = [q["change"] for q in quotes if q["change"] is not None]
    return {
        "as_of": quotes[0]["date"] if quotes else None,
        "average": round(sum(q["price"] for q in quotes) / len(quotes), 2) if quotes else None,
        "count": len(quotes),
        "up": sum(1 for c in changes if c > 0),
        "down": sum(1 for c in changes if c < 0),
        "flat": sum(1 for c in changes if c == 0),
        "generated_at": timezone.now(),
        "quotes": quotes,
    }


def benchmarking(cooperative=None):
    df = yield_by_farm(cooperative)
    if df.empty:
        return df
    df["percentile"] = (df["yield_per_ha"].rank(pct=True) * 100).round(1)
    return df


def cooperative_comparison():
    """Approved volume and average price per cooperative, citywide only.

    The agency dashboard compares cooperatives without naming a farmer or a
    farm, so the summary cannot be traced back to a household.
    """
    volume = {
        row["farm__farmer__cooperative_id"]: float(row["total_kg"] or 0)
        for row in HarvestRecord.objects.filter(status="approved")
        .values("farm__farmer__cooperative_id")
        .annotate(total_kg=Sum("volume_kg"))
    }
    prices = {
        row["cooperative_id"]: (
            float(row["avg_price"] or 0),
            row["quotes"],
        )
        for row in PriceRecord.objects.filter(status="approved")
        .values("cooperative_id")
        .annotate(avg_price=Avg("price_per_kg"), quotes=Count("id"))
    }
    rows = []
    for cooperative in Cooperative.objects.all():
        avg_price, quotes = prices.get(cooperative.pk, (0.0, 0))
        rows.append(
            {
                "cooperative": cooperative.name,
                "barangay": cooperative.barangay,
                "total_kg": volume.get(cooperative.pk, 0.0),
                "avg_price": avg_price,
                "quotes": quotes,
            }
        )
    return sorted(rows, key=lambda r: r["total_kg"], reverse=True)
