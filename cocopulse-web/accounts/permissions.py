"""What a signed-in user is allowed to do, by role.

Data visibility lives in ``accounts.scoping``; this module answers the other
question: which actions a role may take at all. The role comes from the
profile, and a staff or superuser account always counts as an administrator so
a bare Django account still works.
"""

from functools import wraps

from django.core.exceptions import PermissionDenied

WRITER_ROLES = ("admin", "officer")

# One dashboard per role, chosen by the same view so every existing link to
# ``analytics:dashboard`` keeps working whatever the account is.
DASHBOARDS = {
    "admin": "analytics/dashboard_admin.html",
    "officer": "analytics/dashboard_officer.html",
    "agency": "analytics/dashboard_agency.html",
}


def role_for(user):
    """The role that governs ``user``'s workspace, or ``None`` when signed out."""
    if not getattr(user, "is_authenticated", False):
        return None
    if getattr(user, "is_superuser", False) or getattr(user, "is_staff", False):
        return "admin"
    profile = getattr(user, "profile", None)
    return profile.role if profile else None


def can_write(user):
    """Administrators and officers record, import and validate; agency cannot."""
    return role_for(user) in WRITER_ROLES


def dashboard_template(user):
    return DASHBOARDS.get(role_for(user), DASHBOARDS["agency"])


def require_roles(*roles):
    """Refuse the request with a 403 unless the user holds one of ``roles``.

    Applied inside ``login_required`` so an anonymous visitor is still sent to
    the login page rather than shown a bare 403.
    """

    def check(view):
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            if role_for(request.user) not in roles:
                raise PermissionDenied
            return view(request, *args, **kwargs)

        return wrapper

    return check
