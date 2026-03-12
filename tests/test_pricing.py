"""Unit tests for the pricing engine — no database required."""

import pytest
from unittest.mock import MagicMock

from app.services.pricing import (
    american_to_implied_prob,
    implied_prob_to_american,
    market_multiplier,
    prob_reaches_round,
    base_price_for_team,
    market_price_for_team,
    price_future,
)


def make_team(moneyline: int, current_round: int = 1, eliminated: bool = False):
    team = MagicMock()
    team.moneyline_odds = moneyline
    team.current_round = current_round
    team.eliminated = eliminated
    return team


class TestOddsConversion:
    def test_heavy_favorite(self):
        prob = american_to_implied_prob(-400)
        assert abs(prob - 0.8) < 0.01

    def test_underdog(self):
        prob = american_to_implied_prob(+300)
        assert abs(prob - 0.25) < 0.01

    def test_even_money(self):
        prob = american_to_implied_prob(+100)
        assert abs(prob - 0.50) < 0.01

    def test_roundtrip_favorite(self):
        original = -250
        prob = american_to_implied_prob(original)
        recovered = implied_prob_to_american(prob)
        assert abs(recovered - original) <= 2  # within rounding

    def test_roundtrip_underdog(self):
        original = +400
        prob = american_to_implied_prob(original)
        recovered = implied_prob_to_american(prob)
        assert abs(recovered - original) <= 2


class TestMarketMultiplier:
    def test_empty_pot(self):
        assert market_multiplier(0, 0) == 1.0

    def test_no_claims(self):
        assert market_multiplier(10000, 0) == 1.0

    def test_half_claimed(self):
        mult = market_multiplier(10000, 5000)
        assert 1.2 < mult < 1.3

    def test_fully_claimed(self):
        mult = market_multiplier(10000, 10000)
        assert abs(mult - 1.5) < 0.01

    def test_multiplier_never_below_one(self):
        assert market_multiplier(1000, 500) >= 1.0


class TestRoundProbability:
    def test_eliminated_team(self):
        team = make_team(-400, eliminated=True)
        assert prob_reaches_round(team, 6) == 0.0

    def test_already_at_round(self):
        team = make_team(-400, current_round=4)
        assert prob_reaches_round(team, 4) == 1.0

    def test_already_past_round(self):
        team = make_team(-400, current_round=5)
        assert prob_reaches_round(team, 3) == 1.0

    def test_champion_prob_matches_implied(self):
        team = make_team(-400, current_round=1)
        prob = prob_reaches_round(team, 6)
        implied = american_to_implied_prob(-400)
        assert abs(prob - implied) < 0.001

    def test_lower_round_prob_higher(self):
        team = make_team(+500, current_round=1)
        prob_r2 = prob_reaches_round(team, 2)
        prob_champ = prob_reaches_round(team, 6)
        assert prob_r2 > prob_champ


class TestPricing:
    def test_base_price_scales_with_pot(self):
        team = make_team(-400)
        p1 = base_price_for_team(team, 10000)
        p2 = base_price_for_team(team, 20000)
        assert abs(p2 - 2 * p1) < 0.01

    def test_market_price_above_base(self):
        team = make_team(-300)
        bp = base_price_for_team(team, 10000)
        mp = market_price_for_team(team, 10000, 5000)
        assert mp > bp

    def test_future_price_proportional_to_face(self):
        team = make_team(-400, current_round=1)
        p1 = price_future(team, 6, 100)
        p2 = price_future(team, 6, 200)
        assert abs(p2 - 2 * p1) < 0.01
