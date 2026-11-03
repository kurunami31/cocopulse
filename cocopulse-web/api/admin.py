from django.contrib import admin

from .models import ApiKey


@admin.register(ApiKey)
class ApiKeyAdmin(admin.ModelAdmin):
    list_display = ("name", "prefix", "cooperative", "is_active", "last_used_at", "request_count")
    list_filter = ("is_active", "cooperative")
    search_fields = ("name", "prefix", "note")
    readonly_fields = ("prefix", "key_hash", "created_at", "last_used_at", "request_count")
    actions = ("revoke",)

    @admin.action(description="Revoke the selected keys")
    def revoke(self, request, queryset):
        updated = queryset.update(is_active=False)
        self.message_user(request, f"{updated} key(s) revoked.")
