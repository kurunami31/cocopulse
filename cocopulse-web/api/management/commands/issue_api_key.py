"""Issue a read-only API key.

    python manage.py issue_api_key --name "Mati coop mobile app" --cooperative 1
    python manage.py issue_api_key --name "PCA intake script" --citywide

The token is printed once and never stored, so copy it before the command
returns. Only its SHA-256 hash reaches the database.
"""

from django.core.management.base import BaseCommand, CommandError

from api.models import issue
from registry.models import Cooperative


class Command(BaseCommand):
    help = "Create an API key and print it once."

    def add_arguments(self, parser):
        parser.add_argument("--name", required=True, help="Who or what will hold the key")
        parser.add_argument("--cooperative", type=int, help="Cooperative id the key is limited to")
        parser.add_argument(
            "--citywide",
            action="store_true",
            help="Give the key the full dataset (agencies, analysts)",
        )
        parser.add_argument("--note", default="", help="Free note stored with the key")

    def handle(self, *args, **options):
        if options["citywide"] and options["cooperative"]:
            raise CommandError("Choose either --cooperative or --citywide, not both.")

        cooperative = None
        if options["cooperative"]:
            try:
                cooperative = Cooperative.objects.get(pk=options["cooperative"])
            except Cooperative.DoesNotExist:
                raise CommandError(f"No cooperative with id {options['cooperative']}.")

        key, token = issue(options["name"], cooperative=cooperative, note=options["note"])

        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS(f"Key {key.prefix} created for {key.name}"))
        self.stdout.write(f"  scope       {key.scope_label}")
        self.stdout.write(f"  token       {token}")
        self.stdout.write("")
        self.stdout.write(
            "  Send it as:  Authorization: Bearer <token>   or   X-API-Key: <token>"
        )
        self.stdout.write(
            self.style.WARNING("  This token is not stored and cannot be shown again.")
        )
