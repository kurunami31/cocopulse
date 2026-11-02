from django import forms

from accounts.scoping import FARM_PATH, narrow
from registry.models import Cooperative, Farm

from .models import Advisory, HarvestRecord, PriceRecord, TreeConditionRecord


class ScopedForm(forms.ModelForm):
    """A model form whose cooperative and farm lists follow the signed-in user.

    An unscoped account (analyst, agency, administrator) gets every choice, the
    same behaviour as before. A cooperative officer only gets their own, which
    also makes the browser refuse to post somebody else's farm.
    """

    cooperative = None

    def __init__(self, *args, cooperative=None, **kwargs):
        self.cooperative = cooperative
        super().__init__(*args, **kwargs)
        if cooperative is None:
            return
        if "farm" in self.fields:
            self.fields["farm"].queryset = narrow(
                Farm.objects.all(), cooperative, FARM_PATH
            )
        if "cooperative" in self.fields:
            self.fields["cooperative"].queryset = Cooperative.objects.filter(
                pk=cooperative.pk
            )
            self.fields["cooperative"].initial = cooperative


class HarvestForm(ScopedForm):
    class Meta:
        model = HarvestRecord
        fields = ["farm", "date", "volume_kg", "variety"]
        widgets = {"date": forms.DateInput(attrs={"type": "date"})}


class PriceForm(ScopedForm):
    class Meta:
        model = PriceRecord
        fields = ["cooperative", "date", "grade", "price_per_kg", "buyer"]
        widgets = {"date": forms.DateInput(attrs={"type": "date"})}


class TreeConditionForm(ScopedForm):
    class Meta:
        model = TreeConditionRecord
        fields = ["farm", "date", "condition", "pest_notes"]
        widgets = {"date": forms.DateInput(attrs={"type": "date"})}


class AdvisoryForm(ScopedForm):
    class Meta:
        model = Advisory
        fields = ["cooperative", "message", "channel"]
