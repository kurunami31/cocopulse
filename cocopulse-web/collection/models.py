from django.db import models


class StatusMixin(models.Model):
    STATUS = [("pending", "Pending"), ("approved", "Approved"), ("rejected", "Rejected")]
    status = models.CharField(max_length=20, choices=STATUS, default="pending")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        abstract = True


class HarvestRecord(StatusMixin):
    farm = models.ForeignKey("registry.Farm", on_delete=models.CASCADE, related_name="harvests")
    date = models.DateField()
    volume_kg = models.DecimalField(max_digits=10, decimal_places=2)
    variety = models.CharField(max_length=50, default="Mature")

    class Meta:
        ordering = ["-date"]

    def __str__(self):
        return f"{self.farm} | {self.date} | {self.volume_kg} kg"


class TreeConditionRecord(StatusMixin):
    farm = models.ForeignKey("registry.Farm", on_delete=models.CASCADE, related_name="tree_conditions")
    date = models.DateField()
    condition = models.CharField(max_length=100)
    pest_notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-date"]

    def __str__(self):
        return f"{self.farm} | {self.date} | {self.condition}"


class WeatherObservation(models.Model):
    barangay = models.CharField(max_length=100)
    date = models.DateField()
    rainfall_mm = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-date"]

    def __str__(self):
        return f"{self.barangay} | {self.date} | {self.rainfall_mm} mm"


class PriceRecord(StatusMixin):
    cooperative = models.ForeignKey(
        "registry.Cooperative", on_delete=models.CASCADE, related_name="prices"
    )
    date = models.DateField()
    grade = models.CharField(max_length=50, default="Copra Grade 1")
    price_per_kg = models.DecimalField(max_digits=8, decimal_places=2)
    buyer = models.CharField(max_length=120, blank=True)

    class Meta:
        ordering = ["-date"]

    def __str__(self):
        return f"{self.cooperative} | {self.date} | PHP {self.price_per_kg}/kg"


class Advisory(models.Model):
    CHANNELS = [("SMS", "SMS"), ("Meeting", "Cooperative Meeting"), ("Portal", "Web Portal")]
    STATUSES = [("draft", "Draft"), ("sent", "Sent"), ("failed", "Failed")]
    cooperative = models.ForeignKey(
        "registry.Cooperative", on_delete=models.CASCADE, related_name="advisories"
    )
    message = models.TextField()
    channel = models.CharField(max_length=20, choices=CHANNELS, default="SMS")
    # Optional mobile number; when blank the provider logs a "no-number" send,
    # which is what the local console/file providers do for the demo.
    recipient = models.CharField(max_length=40, blank=True)
    date_sent = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUSES, default="draft")
    # What the gateway returned (or why it refused), so a failed send is
    # visible in the admin instead of silently lost.
    provider_ref = models.CharField(max_length=120, blank=True)
    error = models.TextField(blank=True)

    class Meta:
        ordering = ["-id"]

    def __str__(self):
        return f"{self.cooperative} | {self.status}"
