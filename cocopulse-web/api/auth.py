"""Key authentication, scope and throttling for the read-only API.

The scope rule is deliberately the same one the browser session uses: a key tied
to a cooperative reads that cooperative only, a key with no cooperative reads
the citywide dataset. Anything else would give the API a second, quieter set of
visibility rules to keep in step with ``accounts.scoping``.
"""

import re
from functools import wraps

from django.conf import settings
from django.core.cache import cache
from django.db.models import F
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt

from .models import ApiKey, hash_key

TOKEN_RE = re.compile(r"^cp_[0-9a-f]{8}[0-9a-f]{32}$")
THROTTLE_WINDOW_SECONDS = 60


class ApiError(Exception):
    """A failure that travels back as JSON instead of an HTML error page."""

    def __init__(self, status, code, message):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message

    def as_response(self):
        return error_response(self.status, self.code, self.message)


def error_response(status, code, message):
    return JsonResponse(
        {"error": {"code": code, "message": message}}, status=status
    )


def token_from_request(request):
    """Read the key from ``Authorization: Bearer`` or ``X-API-Key``."""
    header = request.META.get("HTTP_AUTHORIZATION", "")
    scheme, _, value = header.partition(" ")
    if scheme.lower() == "bearer" and value.strip():
        return value.strip()
    return request.META.get("HTTP_X_API_KEY", "").strip()


def authenticate(request):
    """Return the ApiKey, or raise ApiError for every failure mode."""
    token = token_from_request(request)
    if not token:
        raise ApiError(
            401,
            "missing_key",
            "Send your key as an Authorization: Bearer header or an X-API-Key header.",
        )
    if not TOKEN_RE.match(token):
        raise ApiError(401, "malformed_key", "That key is not in the expected format.")
    key = (
        ApiKey.objects.select_related("cooperative")
        .filter(key_hash=hash_key(token))
        .first()
    )
    if key is None:
        raise ApiError(401, "unknown_key", "That key is not recognised.")
    if not key.is_active:
        raise ApiError(401, "revoked_key", "That key has been revoked.")
    return key


def scope_of(key):
    """The cooperative a key is limited to, or ``None`` for the full dataset."""
    return key.cooperative


def throttle_left(key):
    """Consume one request from the key's fixed window and report the remainder."""
    limit = getattr(settings, "API_THROTTLE_PER_MINUTE", 120)
    if not limit:
        return None
    bucket = int(timezone.now().timestamp()) // THROTTLE_WINDOW_SECONDS
    cache_key = f"api-throttle:{key.pk}:{bucket}"
    used = cache.get(cache_key, 0) + 1
    cache.set(cache_key, used, THROTTLE_WINDOW_SECONDS)
    return limit - used


def api_view(view):
    """Guard a read-only API view: method, key, throttle, audit, no caching.

    The method is checked before the key so that an unsupported verb is answered
    the same way whether or not a key was sent.

    CSRF is exempted because the API never reads a session or a cookie: identity
    comes from the header alone, so a cross-site request cannot borrow anything.
    Without the exemption Django answers a POST with its own HTML 403 before the
    view can return the documented 405.
    """

    @csrf_exempt
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if request.method != "GET":
            return error_response(
                405,
                "method_not_allowed",
                f"{request.method} is not allowed. This API is read-only; use GET.",
            )
        try:
            key = authenticate(request)
        except ApiError as failure:
            return failure.as_response()

        left = throttle_left(key)
        if left is not None and left < 0:
            return error_response(
                429,
                "rate_limited",
                "Too many requests for this key. Wait a minute and try again.",
            )

        request.api_key = key
        try:
            response = view(request, *args, **kwargs)
        except ApiError as failure:
            # A view can refuse a request too (a bad parameter, a scope denial).
            return failure.as_response()
        if response.status_code < 400:
            ApiKey.objects.filter(pk=key.pk).update(
                last_used_at=timezone.now(), request_count=F("request_count") + 1
            )
        response["Cache-Control"] = "no-store"
        return response

    return wrapper
