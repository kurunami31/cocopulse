"""API keys for the read-only CocoPulse API.

A key is ``cp_`` followed by an 8-hex-character prefix and a 32-hex-character
secret. Only a SHA-256 hash of the whole token is stored: the plaintext is shown
once, when the key is issued, and cannot be recovered afterwards. The prefix is
kept in the clear so a key can still be told apart — and revoked — in the admin.
"""

import hashlib
import secrets

from django.db import models

KEY_PREFIX = "cp_"
PREFIX_HEX = 8
SECRET_HEX = 32


def hash_key(token):
    """The stored form of a token."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def new_token():
    """Return ``(token, prefix)`` for a fresh key."""
    prefix = secrets.token_hex(PREFIX_HEX // 2)
    secret = secrets.token_hex(SECRET_HEX // 2)
    return f"{KEY_PREFIX}{prefix}{secret}", prefix


class ApiKey(models.Model):
    name = models.CharField(max_length=120, help_text="Who or what holds this key")
    prefix = models.CharField(max_length=16, unique=True, editable=False)
    key_hash = models.CharField(max_length=64, unique=True, editable=False)
    cooperative = models.ForeignKey(
        "registry.Cooperative",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="api_keys",
        help_text="Leave empty for a citywide key",
    )
    is_active = models.BooleanField(default=True)
    note = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    last_used_at = models.DateTimeField(null=True, blank=True)
    request_count = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "API key"
        verbose_name_plural = "API keys"

    def __str__(self):
        return f"{self.name} ({self.prefix}, {self.scope_label})"

    @property
    def is_citywide(self):
        return self.cooperative_id is None

    @property
    def scope_label(self):
        return "citywide" if self.is_citywide else self.cooperative.name


def issue(name, cooperative=None, note=""):
    """Create a key and return ``(key, token)``. The token is never stored."""
    token, prefix = new_token()
    key = ApiKey.objects.create(
        name=name,
        prefix=prefix,
        key_hash=hash_key(token),
        cooperative=cooperative,
        note=note,
    )
    return key, token
