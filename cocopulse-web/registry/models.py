from django.db import models


class Cooperative(models.Model):
    PLANS = [("basic", "Basic"), ("standard", "Standard"), ("premium", "Premium")]
    name = models.CharField(max_length=150)
    barangay = models.CharField(max_length=100)
    contact = models.CharField(max_length=100, blank=True)
    plan = models.CharField(max_length=20, choices=PLANS, default="basic")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Farmer(models.Model):
    cooperative = models.ForeignKey(
        Cooperative, on_delete=models.CASCADE, related_name="farmers"
    )
    name = models.CharField(max_length=150)
    contact = models.CharField(max_length=100, blank=True)
    consent_given = models.BooleanField(
        default=False, help_text="Has the farmer consented to data sharing?"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Farm(models.Model):
    farmer = models.ForeignKey(Farmer, on_delete=models.CASCADE, related_name="farms")
    area_ha = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    tree_age_years = models.PositiveIntegerField(default=0)
    barangay = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"Farm #{self.pk} - {self.farmer.name}"
