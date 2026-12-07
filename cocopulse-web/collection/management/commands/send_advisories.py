"""Dispatch queued SMS advisories through the configured provider.

    python manage.py send_advisories
    python manage.py send_advisories --provider file
    python manage.py send_advisories --dry-run

Draft and failed SMS advisories are sent; already-sent rows are skipped unless
``--include-sent`` is passed. A failure marks the row ``failed`` with the
reason and the command carries on with the next one.
"""
from django.core.management.base import BaseCommand

from collection import messaging
from collection.models import Advisory


class Command(BaseCommand):
    help = "Send draft and failed SMS advisories through the SMS provider."

    def add_arguments(self, parser):
        parser.add_argument(
            "--provider",
            choices=sorted(messaging.PROVIDERS),
            help="Provider to use for this run (defaults to SMS_PROVIDER).",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Show what would be sent without calling the provider.",
        )
        parser.add_argument(
            "--limit", type=int, default=0, help="Stop after this many advisories."
        )
        parser.add_argument(
            "--include-sent",
            action="store_true",
            help="Also re-send advisories already marked sent.",
        )

    def handle(self, *args, **options):
        rows = Advisory.objects.filter(channel="SMS")
        if not options["include_sent"]:
            rows = rows.filter(status__in=["draft", "failed"])
        rows = rows.order_by("id")
        if options["limit"]:
            rows = rows[: options["limit"]]

        provider = messaging.get_provider(options.get("provider"))
        total = rows.count()

        if not total:
            self.stdout.write("Nothing to send: no draft or failed SMS advisories.")
            return

        sent = failed = 0
        for advisory in rows:
            label = f"#{advisory.pk} {advisory.cooperative}"
            if options["dry_run"]:
                self.stdout.write(f"DRY  {label} -> {advisory.recipient or '(no number)'}")
                continue

            messaging.dispatch(advisory, provider=provider)
            if advisory.status == "sent":
                sent += 1
                self.stdout.write(
                    self.style.SUCCESS(f"SENT {label} ref={advisory.provider_ref}")
                )
            else:
                failed += 1
                self.stdout.write(
                    self.style.ERROR(f"FAIL {label}: {advisory.error or 'unknown error'}")
                )

        if options["dry_run"]:
            self.stdout.write(f"Dry run: {total} advisory(ies) would be sent via {provider.name}.")
        else:
            self.stdout.write(
                f"Done via {provider.name}: {sent} sent, {failed} failed, {total} considered."
            )
