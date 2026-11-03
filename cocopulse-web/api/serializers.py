"""Turning model rows into plain JSON.

Everything here returns dicts of str, int, float, bool or None, so a response can
never depend on DjangoJSONEncoder's fallbacks. Decimals become floats and dates
become ISO strings; pandas gives back numpy scalars and ``NaT``, which are
translated too.
"""

import math


def num(value):
    """A float, or None for nothing, NaN or an empty value."""
    if value is None:
        return None
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(result) or math.isinf(result) else result


def whole(value):
    """An int, or None."""
    if value is None:
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def day(value):
    """``YYYY-MM-DD`` for a date or datetime, or None."""
    if value is None:
        return None
    try:
        return value.date().isoformat()
    except AttributeError:
        try:
            return value.isoformat()[:10]
        except (AttributeError, TypeError):
            return None


def stamp(value):
    """An ISO-8601 string for a datetime, or None."""
    if value is None:
        return None
    try:
        return value.isoformat()
    except (AttributeError, TypeError):
        return None


def cooperative_row(cooperative):
    return {
        "id": cooperative.pk,
        "name": cooperative.name,
        "barangay": cooperative.barangay,
        "plan": cooperative.plan,
        "is_active": cooperative.is_active,
    }


def harvest_row(record):
    farm = record.farm
    return {
        "id": record.pk,
        "date": day(record.date),
        "volume_kg": num(record.volume_kg),
        "variety": record.variety,
        "farm": farm.pk,
        "barangay": farm.barangay,
        "farmer": farm.farmer.name,
        "cooperative": farm.farmer.cooperative.name,
        "status": record.status,
    }


def advisory_row(advisory):
    return {
        "id": advisory.pk,
        "cooperative": advisory.cooperative.name,
        "message": advisory.message,
        "channel": advisory.channel,
        "status": advisory.status,
        "date_sent": stamp(advisory.date_sent),
    }


def price_trend_row(row):
    return {"month": day(row.get("month")), "avg_price": num(row.get("avg_price"))}


def yield_row(row):
    return {
        "farm": whole(row.get("farm_id")),
        "area_ha": num(row.get("area_ha")),
        "total_kg": num(row.get("total_kg")),
        "yield_per_ha": num(row.get("yield_per_ha")),
    }


def kpis(payload):
    """The dashboard totals, with every number already a plain scalar."""
    return {
        "cooperatives": whole(payload.get("cooperatives")),
        "farmers": whole(payload.get("farmers")),
        "farms": whole(payload.get("farms")),
        "approved_harvests": whole(payload.get("approved_harvests")),
        "pending": whole(payload.get("pending")),
        "total_volume_kg": num(payload.get("total_volume_kg")),
        "average_price_per_kg": num(payload.get("avg_price")),
    }


def quote(row):
    return {
        "buyer": row.get("buyer"),
        "grade": row.get("grade"),
        "cooperative": row.get("cooperative"),
        "price": num(row.get("price")),
        "date": day(row.get("date")),
        "previous": num(row.get("previous")),
        "previous_date": day(row.get("previous_date")),
        "change": num(row.get("change")),
        "change_pct": num(row.get("change_pct")),
    }


def market(payload):
    return {
        "as_of": day(payload.get("as_of")),
        "average": num(payload.get("average")),
        "count": whole(payload.get("count")),
        "up": whole(payload.get("up")),
        "down": whole(payload.get("down")),
        "flat": whole(payload.get("flat")),
        "quotes": [quote(row) for row in payload.get("quotes", [])],
    }
