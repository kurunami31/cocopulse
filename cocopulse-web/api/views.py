"""The read-only CocoPulse API.

Every number here comes from the same ``analytics.services`` functions the
dashboard and the market board use, so an API answer and a screen answer can
never drift apart. The only thing this module adds is shape: an envelope, paging
and a scope note.
"""

from datetime import datetime

from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt

from accounts.scoping import narrow
from analytics import services
from collection.models import Advisory
from registry.models import Cooperative

from .auth import ApiError, api_view, error_response, scope_of
from .serializers import (
    advisory_row,
    cooperative_row,
    harvest_row,
    kpis as kpi_row,
    market as market_row,
    price_trend_row,
    yield_row,
)

API_VERSION = "1.0"

ENDPOINTS = [
    ("GET", "/api/v1/", "Service index, key scope and this list."),
    ("GET", "/api/v1/kpis/", "Headline totals: cooperatives, farmers, farms, harvests, volume, price."),
    ("GET", "/api/v1/market/", "Latest approved quote per buyer, with the previous quote and the change."),
    ("GET", "/api/v1/prices/", "Average copra buying price per month."),
    ("GET", "/api/v1/yield/", "Total volume and yield per hectare for every farm."),
    ("GET", "/api/v1/harvests/", "Approved harvest rows. Takes limit, offset, from and to."),
    ("GET", "/api/v1/advisories/", "Advisory messages with channel, status and sent date."),
    ("GET", "/api/v1/cooperatives/", "The cooperative registry. Citywide keys only."),
]

DEFAULT_LIMIT = 50
MAX_LIMIT = 200


def envelope(request, data, **meta):
    key = request.api_key
    scope = scope_of(key)
    payload_meta = {
        "scope": {
            "cooperative": scope.name if scope else None,
            "citywide": key.is_citywide,
        },
        "generated_at": timezone.now().isoformat(timespec="seconds"),
    }
    payload_meta.update(meta)
    return JsonResponse({"data": data, "meta": payload_meta})


def paging(request):
    """``(limit, offset)`` from the query string, or a 400."""
    raw_limit = request.GET.get("limit", str(DEFAULT_LIMIT))
    raw_offset = request.GET.get("offset", "0")
    try:
        limit = int(raw_limit)
    except (TypeError, ValueError):
        raise ApiError(400, "bad_parameter", "limit must be a whole number.")
    try:
        offset = int(raw_offset)
    except (TypeError, ValueError):
        raise ApiError(400, "bad_parameter", "offset must be a whole number.")
    if limit < 1:
        raise ApiError(400, "bad_parameter", "limit must be 1 or more.")
    if offset < 0:
        raise ApiError(400, "bad_parameter", "offset cannot be negative.")
    return min(limit, MAX_LIMIT), offset


def parsed_day(request, name):
    raw = request.GET.get(name)
    if not raw:
        return None
    try:
        return datetime.strptime(raw, "%Y-%m-%d").date()
    except ValueError:
        raise ApiError(400, "bad_parameter", f"{name} must be a date like 2026-10-01.")


@api_view
def index(request):
    key = request.api_key
    return envelope(
        request,
        {
            "service": "CocoPulse Analytics API",
            "version": API_VERSION,
            "read_only": True,
            "key": {
                "name": key.name,
                "prefix": key.prefix,
                "cooperative": key.cooperative.name if key.cooperative else None,
                "citywide": key.is_citywide,
            },
            "endpoints": [
                {"method": method, "path": path, "description": description}
                for method, path, description in ENDPOINTS
            ],
        },
    )


@api_view
def kpis(request):
    return envelope(request, kpi_row(services.kpis(scope_of(request.api_key))))


@api_view
def market(request):
    return envelope(request, market_row(services.market_board(scope_of(request.api_key))))


@api_view
def prices(request):
    frame = services.price_trends(scope_of(request.api_key))
    rows = [price_trend_row(row) for row in frame.to_dict("records")]
    return envelope(request, rows, count=len(rows))


@api_view
def yield_per_farm(request):
    frame = services.yield_by_farm(scope_of(request.api_key))
    rows = [yield_row(row) for row in frame.to_dict("records")]
    return envelope(request, rows, count=len(rows))


@api_view
def harvests(request):
    limit, offset = paging(request)
    start = parsed_day(request, "from")
    end = parsed_day(request, "to")

    queryset = services.harvest_records(scope_of(request.api_key))
    if start:
        queryset = queryset.filter(date__gte=start)
    if end:
        queryset = queryset.filter(date__lte=end)

    total = queryset.count()
    page = (
        queryset.select_related("farm__farmer__cooperative")
        .order_by("-date", "-id")[offset : offset + limit]
    )
    rows = [harvest_row(record) for record in page]
    return envelope(
        request,
        rows,
        count=total,
        limit=limit,
        offset=offset,
        returned=len(rows),
        more=offset + len(rows) < total,
    )


@api_view
def advisories(request):
    queryset = narrow(
        Advisory.objects.select_related("cooperative"),
        scope_of(request.api_key),
        "cooperative",
    )
    limit, offset = paging(request)
    total = queryset.count()
    rows = [advisory_row(item) for item in queryset[offset : offset + limit]]
    return envelope(request, rows, count=total, limit=limit, offset=offset, returned=len(rows))


@api_view
def cooperatives(request):
    key = request.api_key
    if not key.is_citywide:
        raise ApiError(
            403,
            "scope_denied",
            "This key is limited to one cooperative, so it cannot list the registry. "
            "Ask for a citywide key.",
        )
    rows = [cooperative_row(cooperative) for cooperative in Cooperative.objects.all()]
    return envelope(request, rows, count=len(rows))


@csrf_exempt
def not_found(request, *args, **kwargs):
    """Any /api/ path that matches nothing still answers in JSON."""
    return error_response(
        404,
        "not_found",
        f"No API route matches {request.path}. See /api/v1/ for the list.",
    )
