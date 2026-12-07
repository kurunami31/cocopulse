"""SMS dispatch with a pluggable provider.

The prototype ships two local providers so the advisory flow can be shown end
to end without a paid gateway:

- ``console`` prints each message and returns a fake reference.
- ``file`` appends one JSON line per message to ``SMS_OUTBOX_PATH``
  (``cocopulse-web/var/sms-outbox.jsonl`` by default), which is easy to tail.

A real gateway (Semaphore, Twilio, ...) is a small ``SMSProvider`` subclass
whose ``send`` performs the HTTP call; register it in ``PROVIDERS`` and set
``SMS_PROVIDER`` in the environment.

``dispatch`` is idempotent: an advisory already marked sent is left alone. A
provider failure marks the advisory ``failed`` and records the reason instead
of raising, so one bad number cannot stop a batch.
"""
import json
import uuid
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.utils import timezone


class SMSProvider:
    """A minimal interface: hand a number and a body to a gateway."""

    name = "base"

    def send(self, *, to, body):
        raise NotImplementedError


class ConsoleProvider(SMSProvider):
    name = "console"

    def send(self, *, to, body):
        reference = f"console-{uuid.uuid4().hex[:12]}"
        print(f"[sms:{to or 'no-number'}] {body}  ({reference})")
        return reference


class FileProvider(SMSProvider):
    """Append messages to a JSONL outbox — a local, inspectable delivery log."""

    name = "file"

    def __init__(self, path=None):
        self.path = Path(path or getattr(settings, "SMS_OUTBOX_PATH"))

    def send(self, *, to, body):
        reference = f"file-{uuid.uuid4().hex[:12]}"
        record = {
            "ref": reference,
            "to": to or "",
            "body": body,
            "sent_at": timezone.now().isoformat(timespec="seconds"),
        }
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
        return reference


PROVIDERS = {
    ConsoleProvider.name: ConsoleProvider,
    FileProvider.name: FileProvider,
}


def get_provider(name=None):
    """Build the configured provider, or fail loudly on an unknown name."""
    name = (name or getattr(settings, "SMS_PROVIDER", "console")).strip().lower()
    try:
        return PROVIDERS[name]()
    except KeyError:
        known = ", ".join(sorted(PROVIDERS))
        raise ImproperlyConfigured(
            f"Unknown SMS_PROVIDER {name!r}. Known providers: {known}."
        )


def dispatch(advisory, provider=None):
    """Send one advisory and record the outcome on the row.

    Returns the advisory. ``advisory.status`` becomes ``sent`` or ``failed``;
    an advisory that is already sent is returned untouched.
    """
    if advisory.status == "sent":
        return advisory

    provider = provider or get_provider()
    try:
        reference = provider.send(to=advisory.recipient, body=advisory.message)
    except Exception as exc:  # noqa: BLE001 — a gateway error must not kill a batch
        advisory.status = "failed"
        advisory.error = str(exc)[:1000]
        advisory.save(update_fields=["status", "error"])
        return advisory

    advisory.status = "sent"
    advisory.date_sent = timezone.now()
    advisory.provider_ref = reference
    advisory.error = ""
    advisory.save(update_fields=["status", "date_sent", "provider_ref", "error"])
    return advisory
