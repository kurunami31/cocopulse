"""Which slice of the data a signed-in user is allowed to see.

A cooperative officer works for one cooperative, so the dashboard, the
analytics, the validation queue, the forms and the exports are all narrowed to
that cooperative. Analysts, agency and buyer accounts, and superusers keep the
citywide view — the same data the public landing page summarises.

An officer with no cooperative assigned stays unscoped rather than landing in an
empty application: a half-configured account should not look like a broken one.
"""


def cooperative_for(user):
    """The cooperative a user is limited to, or ``None`` for the full dataset."""
    if not getattr(user, "is_authenticated", False):
        return None
    if getattr(user, "is_superuser", False):
        return None
    # A missing Profile raises RelatedObjectDoesNotExist, which subclasses
    # AttributeError, so the default keeps a bare user account working.
    profile = getattr(user, "profile", None)
    if profile is None or profile.role != "officer":
        return None
    return profile.cooperative


def narrow(queryset, cooperative, lookup):
    """Filter ``queryset`` by ``lookup`` when a cooperative is in force."""
    if cooperative is None:
        return queryset
    return queryset.filter(**{lookup: cooperative})


# The relation that ties each model back to a cooperative. Kept together so a
# new scoped view cannot invent a different path through the schema.
HARVEST_PATH = "farm__farmer__cooperative"
FARM_PATH = "farmer__cooperative"
