"""Account registration forms."""

from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from accounts.models import Profile


class SignUpForm(UserCreationForm):
    """Extended registration form with role and cooperative selection."""

    email = forms.EmailField(
        required=True,
        help_text="Required. Used for account recovery and notifications.",
    )
    role = forms.ChoiceField(
        choices=Profile.ROLES,
        help_text="Your role determines what data you can access.",
    )
    cooperative = forms.ModelChoiceField(
        queryset=None,
        required=False,
        empty_label="Select cooperative (required for officers)",
        help_text="Required for cooperative officers. Leave blank for admins/agency.",
    )

    class Meta:
        model = User
        fields = ("username", "email", "role", "cooperative", "password1", "password2")
        help_texts = {
            "username": "Required. 150 characters or fewer. Letters, digits and @/./+/-/_ only.",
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
        if role != "officer" and cooperative:
            # Allow but not required
            pass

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