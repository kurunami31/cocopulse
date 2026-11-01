from django.contrib import admin
from .models import Cooperative, Farmer, Farm


@admin.register(Cooperative)
class CooperativeAdmin(admin.ModelAdmin):
    list_display = ("name", "barangay", "plan", "is_active")
    list_filter = ("plan", "is_active")
    search_fields = ("name", "barangay")


@admin.register(Farmer)
class FarmerAdmin(admin.ModelAdmin):
    list_display = ("name", "cooperative", "consent_given")
    list_filter = ("cooperative", "consent_given")
    search_fields = ("name",)


@admin.register(Farm)
class FarmAdmin(admin.ModelAdmin):
    list_display = ("id", "farmer", "area_ha", "tree_age_years", "barangay")
    list_filter = ("barangay",)
