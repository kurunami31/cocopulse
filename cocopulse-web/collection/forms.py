from django import forms
from .models import Advisory, HarvestRecord, PriceRecord, TreeConditionRecord


class HarvestForm(forms.ModelForm):
    class Meta:
        model = HarvestRecord
        fields = ["farm", "date", "volume_kg", "variety"]
        widgets = {"date": forms.DateInput(attrs={"type": "date"})}


class PriceForm(forms.ModelForm):
    class Meta:
        model = PriceRecord
        fields = ["cooperative", "date", "grade", "price_per_kg", "buyer"]
        widgets = {"date": forms.DateInput(attrs={"type": "date"})}


class TreeConditionForm(forms.ModelForm):
    class Meta:
        model = TreeConditionRecord
        fields = ["farm", "date", "condition", "pest_notes"]
        widgets = {"date": forms.DateInput(attrs={"type": "date"})}


class AdvisoryForm(forms.ModelForm):
    class Meta:
        model = Advisory
        fields = ["cooperative", "message", "channel"]
