"""In-browser API key management: issue, rotate and revoke.

Key rotation is the reason this page exists. Copying a repository, handing a
laptop to a new officer or suspecting a leak all mean the old token has to stop
working. Doing that from a shell is fine for one key and error-prone for a
handful, so the operations live here: the same owner, scope and note are carried
over to a freshly issued key, and the old one is switched off in the same
transaction. The new token is shown once, through the session, on the next
page load — exactly like the management command.
"""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render

from .forms import ApiKeyForm
from .models import ApiKey, issue

SESSION_TOKEN = "api_new_token"


def _staff_only(request):
    if not request.user.is_staff:
        raise PermissionDenied("Only administrators can manage API keys.")


def _remember_token(request, key, token):
    """Park the plaintext for exactly one page load. It is never stored."""
    request.session[SESSION_TOKEN] = {
        "token": token,
        "prefix": key.prefix,
        "name": key.name,
    }


def _page(request, form=None, status=200):
    return render(
        request,
        "api_keys.html",
        {
            "form": form or ApiKeyForm(),
            "keys": ApiKey.objects.select_related("cooperative"),
            "new_token": request.session.pop(SESSION_TOKEN, None),
        },
        status=status,
    )


@login_required
def keys(request):
    _staff_only(request)
    return _page(request)


@login_required
def key_new(request):
    _staff_only(request)
    if request.method != "POST":
        return redirect("api:keys")

    form = ApiKeyForm(request.POST)
    if not form.is_valid():
        return _page(request, form=form)

    key, token = issue(
        form.cleaned_data["name"],
        cooperative=form.cleaned_data["cooperative"],
        note=form.cleaned_data["note"],
    )
    _remember_token(request, key, token)
    messages.success(request, f"Key {key.prefix} issued for {key.name}.")
    return redirect("api:keys")


@login_required
def key_rotate(request, pk):
    """Retire one key and issue its replacement with the same scope and note."""
    _staff_only(request)
    if request.method != "POST":
        return redirect("api:keys")

    key = get_object_or_404(ApiKey, pk=pk)
    if not key.is_active:
        messages.error(request, f"Key {key.prefix} is already revoked.")
        return redirect("api:keys")

    with transaction.atomic():
        key.is_active = False
        key.save(update_fields=["is_active"])
        replacement, token = issue(key.name, cooperative=key.cooperative, note=key.note)

    _remember_token(request, replacement, token)
    messages.success(
        request,
        f"Rotated {key.prefix}; {replacement.name} now uses {replacement.prefix}.",
    )
    return redirect("api:keys")


@login_required
def key_revoke(request, pk):
    _staff_only(request)
    if request.method != "POST":
        return redirect("api:keys")

    key = get_object_or_404(ApiKey, pk=pk)
    if key.is_active:
        key.is_active = False
        key.save(update_fields=["is_active"])
        messages.success(request, f"Key {key.prefix} revoked.")
    else:
        messages.info(request, f"Key {key.prefix} was already revoked.")
    return redirect("api:keys")
