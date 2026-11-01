from django.contrib.auth.models import User
from django.db import models


class Profile(models.Model):
    ROLES = [
        ("admin", "Administrator / Analyst"),
        ("officer", "Cooperative Officer"),
        ("agency", "Agency / Buyer"),
    ]
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    role = models.CharField(max_length=20, choices=ROLES, default="officer")
    cooperative = models.ForeignKey(
        "registry.Cooperative", on_delete=models.SET_NULL, null=True, blank=True
    )

    def __str__(self):
        return f"{self.user.username} ({self.get_role_display()})"
