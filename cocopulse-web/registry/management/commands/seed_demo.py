"""Seed the database with realistic demo data for the CocoPulse prototype."""
import hashlib
import random
from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from accounts.models import Profile
from api.models import ApiKey, hash_key
from collection.models import (
    Advisory, HarvestRecord, PriceRecord, TreeConditionRecord, WeatherObservation,
)
from registry.models import Cooperative, Farm, Farmer

random.seed(42)

COOPS = [
    ("Badas Coconut Farmers Cooperative", "Badas", "basic"),
    ("Dahican Growers Association", "Dahican", "standard"),
    ("Central Mati Copra Cooperative", "Central", "premium"),
]
FARMER_NAMES = [
    "Rodel Balite", "Marites Udtohan", "Jomar Paglinawan", "Elena Cabrera",
    "Nestor Ampo", "Lorna Bagtong", "Dario Maglasang", "Fe Villanueva",
    "Ricardo Sarmiento", "Analyn Tacsuan", "Benny Omandam", "Cristy Laviña",
]
BARANGAYS = ["Badas", "Dahican", "Central", "Matiao", "Sainz", "Tamisan"]


def _demo_token(label):
    """A fixed, obviously-fake token so a local demo can quote it in one line."""
    secret = hashlib.sha256(f"cocopulse-demo-{label}".encode()).hexdigest()[:32]
    prefix = hashlib.sha256(label.encode()).hexdigest()[:8]
    return f"cp_{prefix}{secret}"


DEMO_KEYS = {
    "Demo citywide key (local only)": _demo_token("citywide"),
    "Demo cooperative key (local only)": _demo_token("cooperative"),
}


class Command(BaseCommand):
    help = "Create demo cooperatives, farmers, farms, and records."

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true", help="Delete existing demo data first")

    def handle(self, *args, **options):
        if options["reset"]:
            HarvestRecord.objects.all().delete()
            PriceRecord.objects.all().delete()
            TreeConditionRecord.objects.all().delete()
            WeatherObservation.objects.all().delete()
            Advisory.objects.all().delete()
            Farm.objects.all().delete()
            Farmer.objects.all().delete()
            Cooperative.objects.all().delete()

        # ---- users ----
        admin, _ = User.objects.get_or_create(
            username="admin", defaults={"email": "admin@example.com", "is_staff": True, "is_superuser": True}
        )
        admin.is_staff = True
        admin.is_superuser = True
        admin.set_password("admin123")
        admin.save()

        officer, _ = User.objects.get_or_create(username="officer")
        officer.set_password("officer123")
        officer.save()

        # A second officer proves the scoping: each one only ever sees their own
        # cooperative's records, even though both work in the same database.
        officer2, _ = User.objects.get_or_create(username="officer2")
        officer2.set_password("officer123")
        officer2.save()

        agency, _ = User.objects.get_or_create(username="agency")
        agency.set_password("agency123")
        agency.save()

        # ---- cooperatives ----
        coops = []
        for name, brgy, plan in COOPS:
            c, _ = Cooperative.objects.get_or_create(
                name=name, defaults={"barangay": brgy, "plan": plan, "contact": "09xx-xxx-xxxx"}
            )
            coops.append(c)

        Profile.objects.update_or_create(user=admin, defaults={"role": "admin", "cooperative": None})
        Profile.objects.update_or_create(user=officer, defaults={"role": "officer", "cooperative": coops[0]})
        Profile.objects.update_or_create(user=officer2, defaults={"role": "officer", "cooperative": coops[1]})
        Profile.objects.update_or_create(user=agency, defaults={"role": "agency", "cooperative": None})

        # ---- farmers + farms ----
        farms = []
        names = iter(FARMER_NAMES)
        for c in coops:
            for _ in range(4):
                f = Farmer.objects.create(
                    cooperative=c, name=next(names), contact="09xx-xxx-xxxx", consent_given=True
                )
                for _ in range(random.randint(1, 2)):
                    farm = Farm.objects.create(
                        farmer=f,
                        area_ha=Decimal(str(round(random.uniform(1.0, 5.5), 2))),
                        tree_age_years=random.randint(5, 45),
                        barangay=c.barangay,
                    )
                    farms.append(farm)

        # ---- 12 months of records ----
        # Calendar months, not 30-day steps: stepping by 30 days drifts the
        # series and silently skips a month (there was no February at all),
        # which then looks like a gap in the charts and the PDF.
        start = date(2025, 11, 1)
        months = []
        for offset in range(12):
            year = start.year + (start.month - 1 + offset) // 12
            month = (start.month - 1 + offset) % 12 + 1
            months.append(date(year, month, 1))

        for farm in farms:
            base = random.uniform(300, 900)
            for d in months:
                vol = round(base * random.uniform(0.75, 1.25), 1)
                auth = "approved" if random.random() > 0.12 else "pending"
                HarvestRecord.objects.create(
                    farm=farm, date=d, volume_kg=Decimal(str(vol)),
                    variety=random.choice(["Mature", "Young"]), status=auth,
                )

        for c in coops:
            price_base = random.uniform(30, 38)
            for d in months:
                PriceRecord.objects.create(
                    cooperative=c, date=d, grade="Copra Grade 1",
                    price_per_kg=Decimal(str(round(price_base * random.uniform(0.9, 1.15), 2))),
                    buyer=random.choice(["Local Trader", "PCA Buying Station", "Processor"]),
                    status="approved" if random.random() > 0.15 else "pending",
                )

        for brgy in BARANGAYS:
            for d in months:
                WeatherObservation.objects.create(
                    barangay=brgy, date=d,
                    rainfall_mm=Decimal(str(round(random.uniform(20, 300), 1))),
                    notes="",
                )

        for farm in random.sample(farms, k=min(8, len(farms))):
            TreeConditionRecord.objects.create(
                farm=farm, date=random.choice(months),
                condition=random.choice(["Healthy", "Aging", "Pest-affected"]),
                pest_notes="", status="approved",
            )

        Advisory.objects.create(
            cooperative=coops[0],
            message="Copra prices are trending up this month. Consider holding stock for one more week.",
            channel="SMS", status="draft",
        )

        self.stdout.write(self.style.SUCCESS(
            f"Seeded {len(coops)} cooperatives, {Farmer.objects.count()} farmers, "
            f"{len(farms)} farms, {HarvestRecord.objects.count()} harvest records, "
            f"{PriceRecord.objects.count()} price records."
        ))
        self.stdout.write(
            "Logins: admin/admin123  officer/officer123  officer2/officer123  agency/agency123"
        )

        self._seed_api_keys(coops)

    def _seed_api_keys(self, coops):
        """One citywide key and one cooperative key, fixed so a demo can quote them."""
        for label, cooperative in (("Demo citywide key (local only)", None),
                                   ("Demo cooperative key (local only)", coops[0] if coops else None)):
            token = DEMO_KEYS[label]
            ApiKey.objects.get_or_create(
                prefix=token[3:11],
                defaults={
                    "name": label,
                    "key_hash": hash_key(token),
                    "cooperative": cooperative,
                    "note": "Seeded for local demos. Revoke before any real deployment.",
                },
            )
        self.stdout.write("")
        for label in DEMO_KEYS:
            self.stdout.write(f"  API {label}: {DEMO_KEYS[label]}")
        self.stdout.write("  Try:  curl -H \"Authorization: Bearer <token>\" http://127.0.0.1:8000/api/v1/")
