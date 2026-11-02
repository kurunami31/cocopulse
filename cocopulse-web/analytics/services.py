"""Analytics engine for the CocoPulse service (pandas).

Every function takes an optional ``cooperative``. Pass one and the numbers are
that cooperative's alone; pass ``None`` and they are citywide. The views decide
which one applies through ``accounts.scoping.cooperative_for``.
"""
import pandas as pd
from django.db.models import Avg, Sum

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


def benchmarking(cooperative=None):
    df = yield_by_farm(cooperative)
    if df.empty:
        return df
    df["percentile"] = (df["yield_per_ha"].rank(pct=True) * 100).round(1)
    return df
