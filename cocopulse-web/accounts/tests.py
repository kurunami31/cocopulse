"""Scoping tests: one cooperative's officer must not see or touch another's data."""

import io
from datetime import date
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from openpyxl import load_workbook

from accounts.models import Profile
from accounts.scoping import cooperative_for
from analytics import services
from collection import importer
from collection.models import Advisory, HarvestRecord, PriceRecord
from registry.models import Cooperative, Farm, Farmer

TODAY = date(2026, 10, 1)


class ScopeBase(TestCase):
    def setUp(self):
        self.alpha = Cooperative.objects.create(name="Alpha Cooperative", barangay="Badas")
        self.beta = Cooperative.objects.create(name="Beta Cooperative", barangay="Dahican")

        self.alpha_farmer = Farmer.objects.create(cooperative=self.alpha, name="Ana Alpha")
        self.beta_farmer = Farmer.objects.create(cooperative=self.beta, name="Ben Beta")
        self.alpha_farm = Farm.objects.create(
            farmer=self.alpha_farmer, area_ha=Decimal("2.00"), barangay="Badas"
        )
        self.beta_farm = Farm.objects.create(
            farmer=self.beta_farmer, area_ha=Decimal("4.00"), barangay="Dahican"
        )

        self.alpha_harvest = HarvestRecord.objects.create(
            farm=self.alpha_farm, date=TODAY, volume_kg=Decimal("100.00"), status="approved"
        )
        self.beta_harvest = HarvestRecord.objects.create(
            farm=self.beta_farm, date=TODAY, volume_kg=Decimal("250.00"), status="approved"
        )
        HarvestRecord.objects.create(
            farm=self.beta_farm, date=TODAY, volume_kg=Decimal("9.00"), status="pending"
        )
        PriceRecord.objects.create(
            cooperative=self.alpha, date=TODAY, price_per_kg=Decimal("40.00"),
            grade="Copra Grade 1", buyer="Alpha Buyer", status="approved",
        )
        PriceRecord.objects.create(
            cooperative=self.beta, date=TODAY, price_per_kg=Decimal("55.00"),
            grade="Copra Grade 1", buyer="Beta Buyer", status="approved",
        )

        self.officer = self.user("officer", "officer", self.alpha)
        self.officer2 = self.user("officer2", "officer", self.beta)
        self.analyst = self.user("analyst", "admin", None)

    def user(self, username, role, cooperative):
        user = User.objects.create_user(username=username, password="pw")
        Profile.objects.create(user=user, role=role, cooperative=cooperative)
        return user

    def login(self, user):
        self.client.force_login(user)


class ScopeResolutionTests(ScopeBase):
    def test_analyst_keeps_the_citywide_view(self):
        self.assertIsNone(cooperative_for(self.analyst))

    def test_officer_is_limited_to_their_cooperative(self):
        self.assertEqual(cooperative_for(self.officer), self.alpha)

    def test_unassigned_officer_is_not_locked_out(self):
        loose = self.user("loose", "officer", None)
        self.assertIsNone(cooperative_for(loose))

    def test_superuser_ignores_a_profile_cooperative(self):
        self.officer.is_superuser = True
        self.officer.save()
        self.assertIsNone(cooperative_for(self.officer))


class ScopedAnalyticsTests(ScopeBase):
    def test_officer_kpis_only_count_their_cooperative(self):
        kpis = services.kpis(self.alpha)
        self.assertEqual(kpis["cooperatives"], 1)
        self.assertEqual(kpis["farmers"], 1)
        self.assertEqual(kpis["farms"], 1)
        self.assertEqual(kpis["approved_harvests"], 1)
        self.assertEqual(kpis["total_volume_kg"], 100.0)
        self.assertEqual(kpis["avg_price"], 40.0)
        # only the citywide view sees the pending row queued for Beta
        self.assertEqual(kpis["pending"], 0)
        self.assertEqual(services.kpis()["pending"], 1)

    def test_officer_yield_table_excludes_other_farms(self):
        frame = services.yield_by_farm(self.alpha)
        self.assertEqual(frame["farm_id"].tolist(), [self.alpha_farm.pk])

    def test_officer_price_trends_use_their_buyers_only(self):
        buyers = services.price_by_buyer(self.alpha)["buyer"].tolist()
        self.assertEqual(buyers, ["Alpha Buyer"])


class ScopedViewsTests(ScopeBase):
    def test_dashboard_totals_are_scoped(self):
        self.login(self.officer)
        response = self.client.get(reverse("analytics:dashboard"))
        self.assertContains(response, "Alpha Cooperative")
        self.assertEqual(response.context["kpis"]["total_volume_kg"], 100.0)

    def test_queue_hides_other_cooperatives(self):
        mine = HarvestRecord.objects.create(
            farm=self.alpha_farm, date=TODAY, volume_kg=Decimal("5.00")
        )
        theirs = HarvestRecord.objects.create(
            farm=self.beta_farm, date=TODAY, volume_kg=Decimal("6.00")
        )
        self.login(self.officer)
        response = self.client.get(reverse("collection:queue"))
        self.assertIn(mine, response.context["harvests"])
        self.assertNotIn(theirs, response.context["harvests"])

    def test_cannot_approve_a_record_from_another_cooperative(self):
        self.login(self.officer)
        url = reverse(
            "collection:set_status",
            args=["harvest", self.beta_harvest.pk, "rejected"],
        )
        response = self.client.post(url)
        self.assertEqual(response.status_code, 404)
        self.beta_harvest.refresh_from_db()
        self.assertEqual(self.beta_harvest.status, "approved")

    def test_can_still_approve_their_own_record(self):
        pending = HarvestRecord.objects.create(
            farm=self.alpha_farm, date=TODAY, volume_kg=Decimal("7.00")
        )
        self.login(self.officer)
        url = reverse("collection:set_status", args=["harvest", pending.pk, "approved"])
        self.assertEqual(self.client.post(url).status_code, 302)
        pending.refresh_from_db()
        self.assertEqual(pending.status, "approved")

    def test_harvest_form_refuses_a_foreign_farm(self):
        self.login(self.officer)
        response = self.client.post(
            reverse("collection:harvest_new"),
            {
                "farm": self.beta_farm.pk,
                "date": "2026-10-05",
                "volume_kg": "12.50",
                "variety": "Mature",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(
            HarvestRecord.objects.filter(farm=self.beta_farm, volume_kg=Decimal("12.50")).exists()
        )

    def test_exports_are_scoped_and_named_for_the_cooperative(self):
        self.login(self.officer)
        response = self.client.get(reverse("reports:export_yield"))
        self.assertIn("alpha-cooperative", response["Content-Disposition"])
        sheet = load_workbook(io.BytesIO(response.content)).active
        farm_ids = [row[0] for row in sheet.iter_rows(min_row=2, values_only=True)]
        self.assertEqual(farm_ids, [self.alpha_farm.pk])


class ScopedImportTests(ScopeBase):
    def upload(self, text):
        return SimpleUploadedFile("rows.csv", text.encode("utf-8"), content_type="text/csv")

    def test_import_skips_rows_from_another_cooperative(self):
        payload = (
            "farm_id,date,volume_kg,variety\n"
            f"{self.alpha_farm.pk},2026-10-02,11.00,Mature\n"
            f"{self.beta_farm.pk},2026-10-03,12.00,Mature\n"
        )
        result = importer.run("harvest", self.upload(payload), cooperative=self.alpha)

        self.assertEqual(result.created, 1)
        self.assertEqual(result.failed, 1)
        self.assertEqual(result.issues[0]["row"], 3)
        self.assertIn("another cooperative", result.issues[0]["message"])
        self.assertFalse(
            HarvestRecord.objects.filter(farm=self.beta_farm, volume_kg=Decimal("12.00")).exists()
        )

    def test_import_price_rows_for_another_cooperative_are_refused(self):
        payload = (
            "cooperative_id,date,grade,price_per_kg,buyer\n"
            f"{self.beta.pk},2026-10-04,Copra Grade 1,58.00,Beta Buyer\n"
        )
        result = importer.run("price", self.upload(payload), cooperative=self.alpha)
        self.assertEqual(result.created, 0)
        self.assertEqual(result.failed, 1)

    def test_citywide_import_still_accepts_every_cooperative(self):
        payload = (
            "farm_id,date,volume_kg,variety\n"
            f"{self.beta_farm.pk},2026-10-06,13.00,Mature\n"
        )
        result = importer.run("harvest", self.upload(payload))
        self.assertEqual(result.created, 1)


class RoleAccessTests(ScopeBase):
    """Each role gets its own dashboard and its own set of allowed actions."""

    def setUp(self):
        super().setUp()
        self.agency = self.user("agency", "agency", None)
        self.agency_farmer = Farmer.objects.create(
            cooperative=self.alpha, name="Private Person", consent_given=True
        )

    def test_each_role_lands_on_its_own_dashboard(self):
        cases = [
            (self.officer, "analytics/dashboard_officer.html"),
            (self.analyst, "analytics/dashboard_admin.html"),
            (self.agency, "analytics/dashboard_agency.html"),
        ]
        for user, template in cases:
            self.login(user)
            response = self.client.get(reverse("analytics:dashboard"))
            self.assertEqual(response.status_code, 200, template)
            self.assertTemplateUsed(response, template)

    def test_officer_dashboard_stays_inside_the_cooperative(self):
        self.login(self.officer)
        response = self.client.get(reverse("analytics:dashboard"))
        self.assertContains(response, "Alpha Cooperative")
        self.assertNotContains(response, "Beta Cooperative")

    def test_agency_cannot_open_any_write_page(self):
        self.login(self.agency)
        names = [
            "collection:harvest_new",
            "collection:price_new",
            "collection:tree_new",
            "collection:advisory_new",
            "collection:advisories",
            "collection:import",
            "collection:queue",
        ]
        for name in names:
            self.assertEqual(self.client.get(reverse(name)).status_code, 403, name)

    def test_refused_action_gets_the_branded_page(self):
        self.login(self.agency)
        response = self.client.get(reverse("collection:queue"))
        self.assertEqual(response.status_code, 403)
        self.assertContains(response, "ERROR 403", status_code=403)

    def test_agency_cannot_approve_or_send(self):
        pending = HarvestRecord.objects.create(
            farm=self.alpha_farm, date=TODAY, volume_kg=Decimal("8.00")
        )
        advisory = Advisory.objects.create(
            cooperative=self.alpha, message="Hold stock", channel="SMS", status="draft"
        )
        self.login(self.agency)
        approved = self.client.post(
            reverse("collection:set_status", args=["harvest", pending.pk, "approved"])
        )
        sent = self.client.post(reverse("collection:advisory_send", args=[advisory.pk]))
        self.assertEqual(approved.status_code, 403)
        self.assertEqual(sent.status_code, 403)
        pending.refresh_from_db()
        advisory.refresh_from_db()
        self.assertEqual(pending.status, "pending")
        self.assertEqual(advisory.status, "draft")

    def test_agency_dashboard_is_aggregated_and_read_only(self):
        self.login(self.agency)
        response = self.client.get(reverse("analytics:dashboard"))
        self.assertContains(response, "Read-only")
        self.assertContains(response, "Cooperative comparison")
        # farmer-level identity never reaches the agency view
        self.assertNotContains(response, self.agency_farmer.name)
        self.assertNotContains(response, "Validation queue")


class SignUpRoleTests(TestCase):
    """Public registration must not mint an analyst account."""

    def setUp(self):
        self.coop = Cooperative.objects.create(name="Alpha Cooperative", barangay="Badas")
        self.password = "Str0ngPassw0rd!xyz"

    def signup(self, **overrides):
        payload = {
            "username": "newuser",
            "email": "new@example.com",
            "role": "officer",
            "cooperative": self.coop.pk,
            "password1": self.password,
            "password2": self.password,
        }
        payload.update(overrides)
        return self.client.post(reverse("signup"), payload)

    def test_signup_cannot_create_an_analyst(self):
        response = self.signup(role="admin")
        self.assertEqual(response.status_code, 200)
        self.assertIn("role", response.context["form"].errors)
        self.assertFalse(User.objects.filter(username="newuser").exists())

    def test_officer_signup_still_needs_a_cooperative(self):
        response = self.signup(cooperative="")
        self.assertIn("cooperative", response.context["form"].errors)

    def test_agency_signup_ignores_a_chosen_cooperative(self):
        response = self.signup(role="agency")
        self.assertEqual(response.status_code, 302)
        profile = Profile.objects.get(user__username="newuser")
        self.assertEqual(profile.role, "agency")
        self.assertIsNone(profile.cooperative)


class AuthPageTests(TestCase):
    """Sign in and sign up share one page; the mode picks the open pane."""

    def test_login_page_opens_on_sign_in(self):
        response = self.client.get(reverse("login"))
        self.assertTemplateUsed(response, "registration/auth.html")
        self.assertEqual(response.context["mode"], "login")
        self.assertContains(response, "Create an account")

    def test_signup_page_opens_on_sign_up(self):
        response = self.client.get(reverse("signup"))
        self.assertTemplateUsed(response, "registration/auth.html")
        self.assertEqual(response.context["mode"], "signup")

    def test_login_still_rejects_bad_credentials(self):
        User.objects.create_user("officer", password="pw")
        response = self.client.post(
            reverse("login"), {"username": "officer", "password": "nope"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "incorrect")
