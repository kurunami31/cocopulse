"""Market board tests: latest quote per buyer, movement, scope and endpoint."""

import json
from datetime import date
from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from accounts.models import Profile
from analytics import services
from collection.models import PriceRecord
from registry.models import Cooperative

LATEST = date(2026, 10, 1)
EARLIER = date(2026, 9, 1)


class MarketFixture(TestCase):
    def setUp(self):
        self.alpha = Cooperative.objects.create(name="Alpha Cooperative", barangay="Badas")
        self.beta = Cooperative.objects.create(name="Beta Cooperative", barangay="Dahican")

        self.trader_now = self.price(self.alpha, "Local Trader", LATEST, "40.00")
        self.price(self.alpha, "Local Trader", EARLIER, "35.00", grade="Copra Grade 2")
        self.price(self.alpha, "Solo Buyer", LATEST, "30.00")
        self.price(self.alpha, "Pending Buyer", LATEST, "99.00", status="pending")
        self.price(self.beta, "Beta Buyer", LATEST, "55.00")

        self.officer = self.user("officer", "officer", self.alpha)
        self.analyst = self.user("analyst", "admin", None)

    def price(self, cooperative, buyer, day, amount, grade="Copra Grade 1", status="approved"):
        return PriceRecord.objects.create(
            cooperative=cooperative,
            date=day,
            price_per_kg=Decimal(amount),
            grade=grade,
            buyer=buyer,
            status=status,
        )

    def user(self, username, role, cooperative):
        user = User.objects.create_user(username=username, password="pw")
        Profile.objects.create(user=user, role=role, cooperative=cooperative)
        return user

    def board(self, cooperative=None):
        return services.market_board(cooperative)

    def quote(self, board, buyer):
        return next(q for q in board["quotes"] if q["buyer"] == buyer)


class MarketBoardServiceTests(MarketFixture):
    def test_latest_quote_carries_the_previous_quote_and_change(self):
        quote = self.quote(self.board(self.alpha), "Local Trader")
        self.assertEqual(quote["price"], 40.0)
        self.assertEqual(quote["previous"], 35.0)
        self.assertEqual(quote["change"], 5.0)
        self.assertEqual(quote["change_pct"], 14.29)
        self.assertEqual(quote["date"], LATEST)
        self.assertEqual(quote["previous_date"], EARLIER)
        self.assertEqual(quote["grade"], "Copra Grade 1")

    def test_a_buyer_with_one_quote_has_no_change(self):
        quote = self.quote(self.board(self.alpha), "Solo Buyer")
        self.assertEqual(quote["price"], 30.0)
        self.assertIsNone(quote["previous"])
        self.assertIsNone(quote["change"])
        self.assertIsNone(quote["change_pct"])

    def test_pending_quotes_never_reach_the_board(self):
        board = self.board()
        self.assertNotIn("Pending Buyer", [q["buyer"] for q in board["quotes"]])

    def test_tally_counts_latest_quotes_only(self):
        board = self.board(self.alpha)
        self.assertEqual(board["count"], 2)
        self.assertEqual(board["average"], 35.0)
        self.assertEqual(board["as_of"], LATEST)
        self.assertEqual((board["up"], board["down"], board["flat"]), (1, 0, 0))

    def test_board_is_scoped_to_one_cooperative(self):
        board = self.board(self.alpha)
        self.assertEqual({q["buyer"] for q in board["quotes"]}, {"Local Trader", "Solo Buyer"})
        self.assertEqual({q["cooperative"] for q in board["quotes"]}, {"Alpha Cooperative"})
        self.assertEqual(self.board()["count"], 3)

    def test_buyer_names_match_case_and_whitespace_insensitively(self):
        self.price(self.alpha, "  local   trader ", LATEST, "41.00")
        board = self.board(self.alpha)
        traders = [q for q in board["quotes"] if q["buyer"].casefold() == "local trader"]
        self.assertEqual(len(traders), 1)
        self.assertEqual(traders[0]["price"], 41.0)


class MarketLiveEndpointTests(MarketFixture):
    def get(self, user):
        self.client.force_login(user)
        return self.client.get(reverse("analytics:market_live"))

    def test_anonymous_visitor_is_sent_to_sign_in(self):
        response = self.client.get(reverse("analytics:market_live"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response["Location"])

    def test_officer_receives_only_their_cooperatives_buyers(self):
        response = self.get(self.officer)
        self.assertEqual(response.status_code, 200)
        payload = json.loads(response.content)
        self.assertEqual({q["buyer"] for q in payload["quotes"]}, {"Local Trader", "Solo Buyer"})

    def test_analyst_receives_the_citywide_board(self):
        payload = json.loads(self.get(self.analyst).content)
        self.assertEqual(payload["count"], 3)
        self.assertIn("Beta Buyer", [q["buyer"] for q in payload["quotes"]])

    def test_post_is_not_allowed(self):
        self.client.force_login(self.officer)
        response = self.client.post(reverse("analytics:market_live"))
        self.assertEqual(response.status_code, 405)
