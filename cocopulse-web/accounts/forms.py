"""Account registration forms."""

from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from accounts.models import Profile


class SignUpForm(UserCreationForm):
    """Extended registration form with role and cooperative selection."""

    email = forms.EmailField(
        required=True,
        help_text="Used for account recovery.",
    )
    # Analyst accounts are not self-service: they see every cooperative's data
    # and can record for any of them, so staff create them in the admin.
    role = forms.ChoiceField(
        choices=[c for c in Profile.ROLES if c[0] != "admin"],
        help_text="Officers are scoped to one cooperative; agencies are read-only.",
    )
    cooperative = forms.ModelChoiceField(
        queryset=None,
        required=False,
        empty_label="Select your cooperative",
        help_text="Required for officers. Agencies skip it.",
    )

    class Meta:
        model = User
        fields = ("username", "email", "role", "cooperative", "password1", "password2")
        help_texts = {
            "username": "Letters, digits and @/./+/-/_ only.",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from registry.models import Cooperative
        self.fields["cooperative"].queryset = Cooperative.objects.order_by("name")
        # Make password help text less verbose
        for field_name in ["password1", "password2"]:
            self.fields[field_name].help_text = ""

    def clean(self):
        cleaned_data = super().clean()
        role = cleaned_data.get("role")
        cooperative = cleaned_data.get("cooperative")

        if role == "officer" and not cooperative:
            self.add_error("cooperative", "Cooperative officers must select a cooperative.")
        if role != "officer":
            # Only an officer's data is scoped to one cooperative; an agency
            # account is citywide read-only, so a leftover selection is dropped.
            cleaned_data["cooperative"] = None

        return cleaned_data

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        if commit:
            user.save()
            Profile.objects.update_or_create(
                user=user,
                defaults={
                    "role": self.cleaned_data["role"],
                    "cooperative": self.cleaned_data["cooperative"],
                },
            )
        return user