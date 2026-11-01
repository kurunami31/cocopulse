"""Analytics engine for the CocoPulse service (pandas)."""
import pandas as pd
from django.db.models import Avg, Sum

from collection.models import HarvestRecord, PriceRecord
from registry.models import Cooperative, Farmer, Farm


def kpis():
    approved = HarvestRecord.objects.filter(status="approved")
    approved_prices = PriceRecord.objects.filter(status="approved")
    return {
        "cooperatives": Cooperative.objects.count(),
        "farmers": Farmer.objects.count(),
        "farms": Farm.objects.count(),
        "approved_harvests": approved.count(),
        "pending": HarvestRecord.objects.filter(status="pending").count()
        + PriceRecord.objects.filter(status="pending").count(),
        "total_volume_kg": float(approved.aggregate(s=Sum("volume_kg"))["s"] or 0),
        "avg_price": float(approved_prices.aggregate(a=Avg("price_per_kg"))["a"] or 0),
    }


def yield_by_farm():
    rows = (
        HarvestRecord.objects.filter(status="approved")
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


def monthly_production():
    rows = list(HarvestRecord.objects.filter(status="approved").values("date", "volume_kg"))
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


def price_trends():
    rows = list(PriceRecord.objects.filter(status="approved").values("date", "price_per_kg"))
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


def price_by_buyer():
    rows = list(PriceRecord.objects.filter(status="approved").values("buyer", "price_per_kg"))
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


def benchmarking():
    df = yield_by_farm()
    if df.empty:
        return df
    df["percentile"] = (df["yield_per_ha"].rank(pct=True) * 100).round(1)
    return df
