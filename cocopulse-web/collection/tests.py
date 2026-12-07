"""SMS outbox: the provider contract, dispatch outcomes, the send view and the command."""
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock

from django.contrib.auth.models import User
from django.core.exceptions import ImproperlyConfigured
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.models import Profile
from collection import messaging
from collection.models import Advisory
from registry.models import Cooperative


class FakeProvider(messaging.SMSProvider):
    name = "fake"

    def __init__(self, fail=False):
        self.fail = fail
        self.sent = []

    def send(self, *, to, body):
        if self.fail:
            raise RuntimeError("gateway down")
        self.sent.append((to, body))
        return "fake-ref-1"


class AdvisoryBase(TestCase):
    def setUp(self):
        self.coop = Cooperative.objects.create(name="Alpha Cooperative", barangay="Badas")
        self.other = Cooperative.objects.create(name="Beta Cooperative", barangay="Dahican")
        self.officer = self.user("officer", self.coop)
        self.officer2 = self.user("officer2", self.other)
        self.analyst = self.user("analyst", None)

    def user(self, username, cooperative):
        user = User.objects.create_user(username=username, password="pw")
        Profile.objects.create(
            user=user,
            role="officer" if cooperative else "admin",
            cooperative=cooperative,
        )
        return user

    def advisory(self, **overrides):
        fields = {
            "cooperative": self.coop,
            "message": "Sell copra this week.",
            "channel": "SMS",
            "recipient": "09170000000",
        }
        fields.update(overrides)
        return Advisory.objects.create(**fields)


class DispatchTests(AdvisoryBase):
    def test_dispatch_marks_sent_and_records_reference(self):
        row = self.advisory()
        provider = FakeProvider()

        messaging.dispatch(row, provider=provider)

        row.refresh_from_db()
        self.assertEqual(row.status, "sent")
        self.assertIsNotNone(row.date_sent)
        self.assertEqual(row.provider_ref, "fake-ref-1")
        self.assertEqual(row.error, "")
        self.assertEqual(provider.sent, [("09170000000", "Sell copra this week.")])

    def test_dispatch_is_idempotent(self):
        row = self.advisory(status="sent", provider_ref="old-ref")
        provider = FakeProvider()

        messaging.dispatch(row, provider=provider)

        row.refresh_from_db()
        self.assertEqual(provider.sent, [])
        self.assertEqual(row.provider_ref, "old-ref")

    def test_provider_failure_marks_failed_without_raising(self):
        row = self.advisory()

        messaging.dispatch(row, provider=FakeProvider(fail=True))

        row.refresh_from_db()
        self.assertEqual(row.status, "failed")
        self.assertIn("gateway down", row.error)
        self.assertIsNone(row.date_sent)

    def test_file_provider_appends_a_json_line(self):
        row = self.advisory()
        with TemporaryDirectory() as folder:
            outbox = Path(folder) / "outbox.jsonl"
            messaging.dispatch(row, provider=messaging.FileProvider(outbox))

            self.assertTrue(outbox.exists())
            line = json.loads(outbox.read_text(encoding="utf-8").strip())
            self.assertEqual(line["to"], "09170000000")
            self.assertEqual(line["body"], "Sell copra this week.")
            self.assertTrue(line["ref"].startswith("file-"))

    def test_console_provider_is_the_default(self):
        with override_settings(SMS_PROVIDER="console"):
            self.assertIsInstance(messaging.get_provider(), messaging.ConsoleProvider)

    def test_unknown_provider_fails_loudly(self):
        with override_settings(SMS_PROVIDER="nope"):
            with self.assertRaises(ImproperlyConfigured):
                messaging.get_provider()


class SendViewTests(AdvisoryBase):
    def test_get_is_not_allowed_to_send(self):
        row = self.advisory()
        self.client.force_login(self.officer)

        response = self.client.get(reverse("collection:advisory_send", args=[row.pk]))

        self.assertRedirects(response, reverse("collection:advisories"))
        row.refresh_from_db()
        self.assertEqual(row.status, "draft")

    def test_officer_sends_own_draft(self):
        row = self.advisory()
        self.client.force_login(self.officer)
        with TemporaryDirectory() as folder:
            outbox = Path(folder) / "outbox.jsonl"
            with override_settings(SMS_PROVIDER="file", SMS_OUTBOX_PATH=outbox):
                response = self.client.post(
                    reverse("collection:advisory_send", args=[row.pk])
                )
            self.assertTrue(outbox.exists())

        self.assertRedirects(response, reverse("collection:advisories"))
        row.refresh_from_db()
        self.assertEqual(row.status, "sent")
        self.assertTrue(row.provider_ref.startswith("file-"))

    def test_officer_cannot_send_another_cooperatives_advisory(self):
        row = self.advisory()
        self.client.force_login(self.officer2)

        response = self.client.post(reverse("collection:advisory_send", args=[row.pk]))

        self.assertEqual(response.status_code, 404)
        row.refresh_from_db()
        self.assertEqual(row.status, "draft")

    def test_non_sms_advisory_is_refused(self):
        row = self.advisory(channel="Meeting")
        self.client.force_login(self.officer)
        with mock.patch.object(messaging, "dispatch") as dispatch:
            self.client.post(reverse("collection:advisory_send", args=[row.pk]))

        dispatch.assert_not_called()
        row.refresh_from_db()
        self.assertEqual(row.status, "draft")

    def test_already_sent_is_not_sent_again(self):
        row = self.advisory(status="sent", provider_ref="old-ref")
        self.client.force_login(self.officer)
        with mock.patch.object(messaging, "dispatch") as dispatch:
            self.client.post(reverse("collection:advisory_send", args=[row.pk]))

        dispatch.assert_not_called()
        row.refresh_from_db()
        self.assertEqual(row.provider_ref, "old-ref")


class CommandTests(AdvisoryBase):
    def test_dry_run_changes_nothing(self):
        row = self.advisory()
        out = io.StringIO()

        call_command("send_advisories", "--dry-run", stdout=out)

        row.refresh_from_db()
        self.assertEqual(row.status, "draft")
        self.assertIn("would be sent", out.getvalue())

    def test_command_sends_drafts_and_skips_sent(self):
        draft = self.advisory()
        sent = self.advisory(status="sent", provider_ref="old-ref")
        out = io.StringIO()

        with override_settings(SMS_PROVIDER="console"):
            call_command("send_advisories", stdout=out)

        draft.refresh_from_db()
        sent.refresh_from_db()
        self.assertEqual(draft.status, "sent")
        self.assertEqual(sent.provider_ref, "old-ref")
        self.assertIn("1 sent, 0 failed", out.getvalue())

    def test_command_reports_when_there_is_nothing_to_send(self):
        out = io.StringIO()

        call_command("send_advisories", stdout=out)

        self.assertIn("Nothing to send", out.getvalue())
