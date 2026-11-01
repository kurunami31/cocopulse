from django.contrib import admin
from .models import (
    HarvestRecord, TreeConditionRecord, WeatherObservation, PriceRecord, Advisory
)


@admin.register(HarvestRecord)
class HarvestRecordAdmin(admin.ModelAdmin):
    list_display = ("farm", "date", "volume_kg", "variety", "status")
    list_filter = ("status", "variety")
    date_hierarchy = "date"


@admin.register(TreeConditionRecord)
class TreeConditionRecordAdmin(admin.ModelAdmin):
    list_display = ("farm", "date", "condition", "status")
    list_filter = ("status",)


@admin.register(WeatherObservation)
class WeatherObservationAdmin(admin.ModelAdmin):
    list_display = ("barangay", "date", "rainfall_mm")
    list_filter = ("barangay",)


@admin.register(PriceRecord)
class PriceRecordAdmin(admin.ModelAdmin):
    list_display = ("cooperative", "date", "grade", "price_per_kg", "buyer", "status")
    list_filter = ("status", "grade")
    date_hierarchy = "date"


@admin.register(Advisory)
class AdvisoryAdmin(admin.ModelAdmin):
    list_display = ("cooperative", "channel", "status", "date_sent")
    list_filter = ("channel", "status")
