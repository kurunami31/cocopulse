from django.contrib.auth.models import User
from django.db import models


class Report(models.Model):
    TYPES = [
        ("yield", "Yield Analysis"),
        ("price", "Price Trends"),
        ("agency", "Agency Package"),
    ]
    cooperative = models.ForeignKey(
        "registry.Cooperative", on_delete=models.SET_NULL, null=True, blank=True, related_name="reports"
    )
    report_type = models.CharField(max_length=20, choices=TYPES, default="yield")
    period = models.CharField(max_length=50, blank=True)
    generated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.get_report_type_display()} | {self.period or 'all periods'}"
