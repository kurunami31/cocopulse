"""API v1: key handling, scope, paging, throttle and the error envelope."""

import json
from datetime import date
from decimal import Decimal

from django.core.cache import cache
from django.test import Client, TestCase, override_settings

from collection.models import Advisory, HarvestRecord, PriceRecord
from registry.models import Cooperative, Farm, Farmer

from . import models as api_models

JAN = date(2026, 1, 15)
FEB = date(2026, 2, 15)
DEC = date(2025, 12, 15)


class ApiFixture(TestCase):
    def setUp(self):
        cache.clear()
        self.alpha = Cooperative.objects.create(name="Alpha Cooperative", barangay="Badas")
        self.beta = Cooperative.objects.create(name="Beta Cooperative", barangay="Dahican")

        self.alpha_farm = Farm.objects.create(
            farmer=Farmer.objects.create(cooperative=self.alpha, name="Ana Alpha"),
            area_ha=Decimal("2.00"),
            barangay="Badas",
            tree_age_years=10,
        )
        self.beta_farm = Farm.objects.create(
            farmer=Farmer.objects.create(cooperative=self.beta, name="Ben Beta"),
            area_ha=Decimal("1.00"),
            barangay="Dahican",
            tree_age_years=8,
        )

        # Records are pending until an officer approves them, so an approved row
        # has to say so. Pending rows are the ones the API must never expose.
        self.alpha_harvest = HarvestRecord.objects.create(
            farm=self.alpha_farm, date=JAN, volume_kg=Decimal("400.00"), status="approved"
        )
        HarvestRecord.objects.create(
            farm=self.alpha_farm, date=FEB, volume_kg=Decimal("100.00"), status="pending"
        )
        self.beta_harvest = HarvestRecord.objects.create(
            farm=self.beta_farm, date=date(2026, 1, 20), volume_kg=Decimal("300.00"),
            status="approved",
        )

        PriceRecord.objects.create(
            cooperative=self.alpha, date=JAN, price_per_kg=Decimal("40.00"),
            buyer="Local Trader", status="approved",
        )
        PriceRecord.objects.create(
            cooperative=self.alpha, date=DEC, price_per_kg=Decimal("35.00"),
            buyer="Local Trader", status="approved",
        )
        PriceRecord.objects.create(
            cooperative=self.alpha, date=JAN, price_per_kg=Decimal("99.00"),
            buyer="Pending Buyer", status="pending",
        )
        PriceRecord.objects.create(
            cooperative=self.beta, date=JAN, price_per_kg=Decimal("55.00"), buyer="Beta Buyer",
            status="approved",
        )

        Advisory.objects.create(cooperative=self.alpha, message="Sell this week", status="sent")
        Advisory.objects.create(cooperative=self.beta, message="Hold copra", status="draft")

        self.coop_key, self.coop_token = api_models.issue("Alpha field app", cooperative=self.alpha)
        self.city_key, self.city_token = api_models.issue("PCA intake script")

    # ---------------------------------------------------------------- helpers
    def get(self, path, token=None, **params):
        headers = {"HTTP_AUTHORIZATION": f"Bearer {token}"} if token else {}
        return self.client.get(path, params, **headers)

    def post(self, path, token=None):
        headers = {"HTTP_AUTHORIZATION": f"Bearer {token}"} if token else {}
        return self.client.post(path, {}, **headers)

    def payload(self, response):
        return json.loads(response.content)

    def scoped(self, path, **params):
        return self.get(path, token=self.coop_token, **params)

    def citywide(self, path, **params):
        return self.get(path, token=self.city_token, **params)


class KeyAuthenticationTests(ApiFixture):
    def test_a_request_without_a_key_is_rejected(self):
        response = self.client.get("/api/v1/")
        self.assertEqual(response.status_code, 401)
        self.assertEqual(self.payload(response)["error"]["code"], "missing_key")

    def test_a_malformed_key_is_rejected(self):
        response = self.get("/api/v1/", token="not-a-real-key")
        self.assertEqual(response.status_code, 401)
        self.assertEqual(self.payload(response)["error"]["code"], "malformed_key")

    def test_an_unknown_key_is_rejected(self):
        response = self.get("/api/v1/", token="cp_" + "a" * 40)
        self.assertEqual(response.status_code, 401)
        self.assertEqual(self.payload(response)["error"]["code"], "unknown_key")

    def test_a_revoked_key_is_rejected(self):
        self.coop_key.is_active = False
        self.coop_key.save()
        response = self.scoped("/api/v1/")
        self.assertEqual(response.status_code, 401)
        self.assertEqual(self.payload(response)["error"]["code"], "revoked_key")

    def test_the_x_api_key_header_is_accepted(self):
        response = self.client.get("/api/v1/", HTTP_X_API_KEY=self.coop_token)
        self.assertEqual(response.status_code, 200)

    def test_a_write_is_method_not_allowed(self):
        response = self.post("/api/v1/", token=self.coop_token)
        self.assertEqual(response.status_code, 405)
        self.assertEqual(self.payload(response)["error"]["code"], "method_not_allowed")

    def test_a_write_without_a_key_is_still_method_not_allowed(self):
        response = self.post("/api/v1/")
        self.assertEqual(response.status_code, 405)

    def test_a_write_is_not_swallowed_by_csrf(self):
        """The test client defaults to no CSRF checks, so the live behaviour
        (Django's HTML 403) only shows with the checks switched on."""
        client = Client(enforce_csrf_checks=True)
        response = client.post(
            "/api/v1/", {}, HTTP_AUTHORIZATION=f"Bearer {self.coop_token}"
        )
        self.assertEqual(response.status_code, 405)
        self.assertEqual(json.loads(response.content)["error"]["code"], "method_not_allowed")

        allowed = client.get("/api/v1/", HTTP_AUTHORIZATION=f"Bearer {self.coop_token}")
        self.assertEqual(allowed.status_code, 200)

    def test_answers_are_never_cached(self):
        response = self.scoped("/api/v1/")
        self.assertEqual(response["Cache-Control"], "no-store")

    def test_an_unknown_path_answers_in_json(self):
        response = self.scoped("/api/v1/nope/")
        self.assertEqual(response.status_code, 404)
        self.assertEqual(self.payload(response)["error"]["code"], "not_found")


class IndexTests(ApiFixture):
    def test_the_index_describes_the_service_and_the_endpoints(self):
        body = self.payload(self.scoped("/api/v1/"))
        data = body["data"]
        self.assertEqual(data["service"], "CocoPulse Analytics API")
        self.assertTrue(data["read_only"])
        paths = [row["path"] for row in data["endpoints"]]
        self.assertIn("/api/v1/kpis/", paths)
        self.assertIn("/api/v1/market/", paths)
        self.assertEqual(len(paths), 8)

    def test_the_index_reports_the_scope_of_the_key(self):
        scoped = self.payload(self.scoped("/api/v1/"))
        self.assertEqual(scoped["data"]["key"]["cooperative"], "Alpha Cooperative")
        self.assertFalse(scoped["data"]["key"]["citywide"])
        self.assertEqual(scoped["meta"]["scope"]["cooperative"], "Alpha Cooperative")

        city = self.payload(self.citywide("/api/v1/"))
        self.assertIsNone(city["data"]["key"]["cooperative"])
        self.assertTrue(city["data"]["key"]["citywide"])


class ScopeTests(ApiFixture):
    def test_a_cooperative_key_sees_one_cooperative(self):
        data = self.payload(self.scoped("/api/v1/kpis/"))["data"]
        self.assertEqual(data["cooperatives"], 1)
        self.assertEqual(data["farmers"], 1)
        self.assertEqual(data["farms"], 1)
        self.assertEqual(data["total_volume_kg"], 400.0)

    def test_a_citywide_key_sees_the_whole_dataset(self):
        data = self.payload(self.citywide("/api/v1/kpis/"))["data"]
        self.assertEqual(data["cooperatives"], 2)
        self.assertEqual(data["farmers"], 2)
        self.assertEqual(data["total_volume_kg"], 700.0)

    def test_pending_records_are_never_exposed(self):
        data = self.payload(self.scoped("/api/v1/kpis/"))["data"]
        self.assertEqual(data["approved_harvests"], 1)
        self.assertEqual(data["pending"], 2)          # one harvest + one price

        rows = self.payload(self.scoped("/api/v1/harvests/"))["data"]
        self.assertEqual([row["id"] for row in rows], [self.alpha_harvest.pk])

    def test_the_market_board_follows_the_key(self):
        scoped = self.payload(self.scoped("/api/v1/market/"))["data"]
        self.assertEqual({q["buyer"] for q in scoped["quotes"]}, {"Local Trader"})
        self.assertEqual(scoped["count"], 1)
        self.assertEqual(scoped["quotes"][0]["change"], 5.0)

        city = self.payload(self.citywide("/api/v1/market/"))["data"]
        self.assertEqual({q["buyer"] for q in city["quotes"]}, {"Local Trader", "Beta Buyer"})

    def test_prices_and_yield_are_scoped(self):
        prices = self.payload(self.scoped("/api/v1/prices/"))["data"]
        self.assertTrue(all(row["avg_price"] for row in prices))
        self.assertEqual(len(prices), 2)              # December + January

        farms = self.payload(self.scoped("/api/v1/yield/"))["data"]
        self.assertEqual([row["farm"] for row in farms], [self.alpha_farm.pk])
        self.assertEqual(farms[0]["yield_per_ha"], 200.0)
        self.assertEqual(len(self.payload(self.citywide("/api/v1/yield/"))["data"]), 2)

    def test_advisories_are_scoped(self):
        rows = self.payload(self.scoped("/api/v1/advisories/"))["data"]
        self.assertEqual([row["message"] for row in rows], ["Sell this week"])
        self.assertEqual(len(self.payload(self.citywide("/api/v1/advisories/"))["data"]), 2)

    def test_the_registry_route_is_citywide_only(self):
        denied = self.scoped("/api/v1/cooperatives/")
        self.assertEqual(denied.status_code, 403)
        self.assertEqual(self.payload(denied)["error"]["code"], "scope_denied")

        allowed = self.citywide("/api/v1/cooperatives/")
        self.assertEqual(allowed.status_code, 200)
        names = [row["name"] for row in self.payload(allowed)["data"]]
        self.assertEqual(names, ["Alpha Cooperative", "Beta Cooperative"])


class PagingTests(ApiFixture):
    def setUp(self):
        super().setUp()
        self.extra = [
            HarvestRecord.objects.create(
                farm=self.alpha_farm, date=date(2026, 3, day), volume_kg=Decimal("50.00"),
                status="approved",
            )
            for day in (1, 2, 3)
        ]

    def test_a_page_reports_its_bounds(self):
        body = self.payload(self.scoped("/api/v1/harvests/", limit=2))
        self.assertEqual(len(body["data"]), 2)
        self.assertEqual(body["meta"]["count"], 4)
        self.assertEqual(body["meta"]["returned"], 2)
        self.assertTrue(body["meta"]["more"])

        last = self.payload(self.scoped("/api/v1/harvests/", limit=2, offset=3))
        self.assertEqual(len(last["data"]), 1)
        self.assertFalse(last["meta"]["more"])

    def test_newest_harvests_come_first(self):
        rows = self.payload(self.scoped("/api/v1/harvests/"))["data"]
        self.assertEqual(rows[0]["date"], "2026-03-03")
        self.assertEqual(rows[-1]["date"], "2026-01-15")

    def test_the_limit_is_capped(self):
        body = self.payload(self.scoped("/api/v1/harvests/", limit=5000))
        self.assertEqual(body["meta"]["limit"], 200)

    def test_a_bad_limit_is_a_400(self):
        for value in ("abc", "0", "-3"):
            response = self.scoped("/api/v1/harvests/", limit=value)
            self.assertEqual(response.status_code, 400, value)
            self.assertEqual(self.payload(response)["error"]["code"], "bad_parameter")

    def test_a_bad_offset_is_a_400(self):
        for value in ("abc", "-1"):
            response = self.scoped("/api/v1/harvests/", offset=value)
            self.assertEqual(response.status_code, 400, value)

    def test_dates_filter_the_page(self):
        included = self.payload(
            self.scoped("/api/v1/harvests/", **{"from": "2026-02-01", "to": "2026-03-02"})
        )["data"]
        self.assertEqual([row["date"] for row in included], ["2026-03-02", "2026-03-01"])

        on_one_day = self.payload(
            self.scoped("/api/v1/harvests/", **{"from": "2026-03-03", "to": "2026-03-03"})
        )["data"]
        self.assertEqual(len(on_one_day), 1)

    def test_a_bad_date_is_a_400(self):
        response = self.scoped("/api/v1/harvests/", **{"from": "03/03/2026"})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.payload(response)["error"]["code"], "bad_parameter")

    def test_a_harvest_row_carries_its_farm_and_cooperative(self):
        row = self.payload(self.scoped("/api/v1/harvests/"))["data"][0]
        self.assertEqual(row["farm"], self.alpha_farm.pk)
        self.assertEqual(row["farmer"], "Ana Alpha")
        self.assertEqual(row["cooperative"], "Alpha Cooperative")
        self.assertEqual(row["barangay"], "Badas")
        self.assertEqual(row["status"], "approved")


class AuditTests(ApiFixture):
    def test_a_successful_call_stamps_the_key(self):
        self.assertIsNone(self.coop_key.last_used_at)
        self.scoped("/api/v1/")
        self.scoped("/api/v1/kpis/")
        self.coop_key.refresh_from_db()
        self.assertIsNotNone(self.coop_key.last_used_at)
        self.assertEqual(self.coop_key.request_count, 2)
        self.city_key.refresh_from_db()
        self.assertEqual(self.city_key.request_count, 0)

    def test_a_refused_call_does_not_stamp_the_key(self):
        self.scoped("/api/v1/harvests/", limit="nope")
        self.post("/api/v1/", token=self.coop_token)
        self.get("/api/v1/", token="cp_" + "b" * 40)
        self.coop_key.refresh_from_db()
        self.assertIsNone(self.coop_key.last_used_at)
        self.assertEqual(self.coop_key.request_count, 0)


@override_settings(API_THROTTLE_PER_MINUTE=3)
class ThrottleTests(ApiFixture):
    def test_the_key_is_cut_off_past_its_allowance(self):
        for _ in range(3):
            self.assertEqual(self.scoped("/api/v1/").status_code, 200)
        blocked = self.scoped("/api/v1/")
        self.assertEqual(blocked.status_code, 429)
        self.assertEqual(self.payload(blocked)["error"]["code"], "rate_limited")

    def test_a_second_key_keeps_its_own_allowance(self):
        for _ in range(3):
            self.scoped("/api/v1/")
        self.assertEqual(self.scoped("/api/v1/").status_code, 429)
        self.assertEqual(self.citywide("/api/v1/").status_code, 200)

    def test_the_window_expires(self):
        for _ in range(3):
            self.scoped("/api/v1/")
        self.assertEqual(self.scoped("/api/v1/").status_code, 429)
        cache.clear()
        self.assertEqual(self.scoped("/api/v1/").status_code, 200)


class TokenTests(TestCase):
    def test_a_token_has_the_documented_shape(self):
        key, token = api_models.issue("Shape check")
        self.assertTrue(token.startswith("cp_"))
        self.assertEqual(len(token), 3 + 8 + 32)
        self.assertEqual(key.prefix, token[3:11])
        self.assertEqual(len(key.key_hash), 64)

    def test_the_token_is_never_stored_in_the_clear(self):
        key, token = api_models.issue("No plaintext")
        self.assertNotIn(token, str(key.__dict__))
        self.assertNotEqual(key.key_hash, token)
        self.assertEqual(key.key_hash, api_models.hash_key(token))

    def test_two_keys_never_collide(self):
        seen = {api_models.issue("k")[0].prefix for _ in range(20)}
        self.assertEqual(len(seen), 20)

    def test_a_key_without_a_cooperative_is_citywide(self):
        key, _ = api_models.issue("Agency")
        self.assertTrue(key.is_citywide)
        self.assertEqual(key.scope_label, "citywide")
