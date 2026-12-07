"""The small form behind the in-browser API key pages."""

from django import forms

from registry.models import Cooperative


class ApiKeyForm(forms.Form):
    """Name a key and pick its scope.

    Leaving the cooperative empty makes the key citywide, which is what an
    agency or an analyst needs. Everything else about a key (token, hash,
    prefix) is generated, never typed.
    """

    name = forms.CharField(
        max_length=120,
        help_text="Who or what will hold this key.",
    )
    cooperative = forms.ModelChoiceField(
        queryset=Cooperative.objects.order_by("name"),
        required=False,
        empty_label="Citywide — every cooperative",
        help_text="Pick one cooperative to keep the key scoped to it.",
    )
    note = forms.CharField(
        max_length=200,
        required=False,
        help_text="Optional. Stored next to the key, never shown to its holder.",
    )
