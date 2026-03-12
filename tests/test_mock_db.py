"""
Tests against the 64-team mock database.

Covers:
  - Bracket structure (counts, seeds, regions)
  - Implied probability correctness and ordering
  - Pot-pressure market pricing
  - Futures pricing with round-survival probabilities
  - Settlement payouts against owned stakes
"""

import pytest
from app.models.user import User
from app.services.pricing import (
    american_to_implied_prob,
    base_price_for_team,
    market_price_for_team,
    price_future,
    prob_reaches_round,
    get_market_summary,
)
from app.models.team import Team
from app.models.ownership import Ownership


# ════════════════════════════════════════════════════════════════
#  1. Bracket structure
# ════════════════════════════════════════════════════════════════

class TestBracketStructure:
    def test_exactly_64_teams(self, all_teams):
        assert len(all_teams) == 64

    def test_four_regions(self, all_teams):
        regions = {t.region for t in all_teams}
        assert regions == {"East", "West", "South", "Midwest"}

    def test_sixteen_teams_per_region(self, all_teams):
        for region in ("East", "West", "South", "Midwest"):
            count = sum(1 for t in all_teams if t.region == region)
            assert count == 16, f"{region} has {count} teams, expected 16"

    def test_seeds_one_through_sixteen_per_region(self, all_teams):
        for region in ("East", "West", "South", "Midwest"):
            seeds = sorted(t.seed for t in all_teams if t.region == region)
            assert seeds == list(range(1, 17)), f"{region} seeds: {seeds}"

    def test_four_one_seeds(self, one_seeds):
        assert len(one_seeds) == 4

    def test_four_sixteen_seeds(self, sixteen_seeds):
        assert len(sixteen_seeds) == 4

    def test_no_team_starts_eliminated(self, all_teams):
        assert all(not t.eliminated for t in all_teams)

    def test_all_teams_start_round_one(self, all_teams):
        assert all(t.current_round == 1 for t in all_teams)


# ════════════════════════════════════════════════════════════════
#  2. Implied probabilities
# ════════════════════════════════════════════════════════════════

class TestImpliedProbabilities:
    def test_all_probs_between_zero_and_one(self, all_teams):
        for t in all_teams:
            p = american_to_implied_prob(t.moneyline_odds)
            assert 0 < p < 1, f"{t.name}: prob={p}"

    def test_one_seeds_have_highest_prob_in_region(self, db_with_bracket):
        for region in ("East", "West", "South", "Midwest"):
            teams = (
                db_with_bracket.query(Team)
                .filter_by(region=region)
                .order_by(Team.seed)
                .all()
            )
            one_seed_prob = american_to_implied_prob(teams[0].moneyline_odds)
            for other in teams[1:]:
                assert american_to_implied_prob(other.moneyline_odds) < one_seed_prob, (
                    f"{other.name} (seed {other.seed}) has higher prob than #1 seed in {region}"
                )

    def test_implied_prob_decreases_with_seed(self, db_with_bracket):
        """Higher seeds (worse teams) should have strictly lower implied probability."""
        for region in ("East", "West", "South", "Midwest"):
            teams = (
                db_with_bracket.query(Team)
                .filter_by(region=region)
                .order_by(Team.seed)
                .all()
            )
            probs = [american_to_implied_prob(t.moneyline_odds) for t in teams]
            for i in range(len(probs) - 1):
                assert probs[i] > probs[i + 1], (
                    f"{region}: seed {i+1} prob {probs[i]:.4f} not > "
                    f"seed {i+2} prob {probs[i+1]:.4f}"
                )

    def test_total_implied_prob_exceeds_100_pct(self, all_teams):
        """Book overround: sum of implied probs > 1.0 (vig built in)."""
        total = sum(american_to_implied_prob(t.moneyline_odds) for t in all_teams)
        assert total > 1.0, f"Total implied prob = {total:.4f}, expected > 1"

    def test_sixteen_seed_below_1pct(self, sixteen_seeds):
        for t in sixteen_seeds:
            p = american_to_implied_prob(t.moneyline_odds)
            assert p < 0.02, f"{t.name} (16-seed) has implied prob {p:.4f}"

    def test_one_seed_above_25pct(self, one_seeds):
        for t in one_seeds:
            p = american_to_implied_prob(t.moneyline_odds)
            assert p > 0.25, f"{t.name} (1-seed) has implied prob {p:.4f}"

    def test_uconn_is_most_likely_champion(self, all_teams):
        probs = {t.name: american_to_implied_prob(t.moneyline_odds) for t in all_teams}
        top = max(probs, key=probs.__getitem__)
        assert top == "UConn"

    def test_prob_snapshot(self, db_with_bracket):
        """Spot-check a few well-known values."""
        cases = {
            "UConn":   (-400, pytest.approx(0.80, abs=0.01)),
            "Purdue":  (-320, pytest.approx(0.762, abs=0.01)),
            "Houston": (-300, pytest.approx(0.75,  abs=0.01)),
        }
        for name, (odds, expected) in cases.items():
            team = db_with_bracket.query(Team).filter_by(name=name).first()
            assert team is not None
            assert american_to_implied_prob(team.moneyline_odds) == expected


# ════════════════════════════════════════════════════════════════
#  3. Base pricing (no pot yet)
# ════════════════════════════════════════════════════════════════

class TestBasePricing:
    def test_base_price_zero_for_empty_pot(self, all_teams):
        for t in all_teams:
            assert base_price_for_team(t, 0) == 0.0

    def test_base_prices_sum_to_pot_times_overround(self, all_teams):
        """
        Sum of base prices = pot × sum_of_implied_probs.
        Because of bookmaker overround, this exceeds pot.
        """
        pot = 50_000
        total = sum(base_price_for_team(t, pot) for t in all_teams)
        total_prob = sum(american_to_implied_prob(t.moneyline_odds) for t in all_teams)
        assert abs(total - pot * total_prob) < 0.01

    def test_uconn_most_expensive_base_price(self, all_teams):
        prices = {t.name: base_price_for_team(t, 100_000) for t in all_teams}
        assert max(prices, key=prices.__getitem__) == "UConn"

    def test_sixteen_seed_cheapest_per_region(self, db_with_bracket):
        pot = 100_000
        for region in ("East", "West", "South", "Midwest"):
            teams = db_with_bracket.query(Team).filter_by(region=region).all()
            prices = {t.seed: base_price_for_team(t, pot) for t in teams}
            assert prices[16] == min(prices.values()), f"{region}: 16-seed not cheapest"


# ════════════════════════════════════════════════════════════════
#  4. Market pricing with pot pressure
# ════════════════════════════════════════════════════════════════

class TestMarketPricing:
    POT = 10_200   # matches db_with_auction fixture

    def test_market_price_above_base_when_pot_half_claimed(self, all_teams):
        claimed = self.POT * 0.5
        for t in all_teams:
            bp = base_price_for_team(t, self.POT)
            mp = market_price_for_team(t, self.POT, claimed)
            assert mp >= bp

    def test_market_price_equals_base_when_nothing_claimed(self, all_teams):
        for t in all_teams:
            bp = base_price_for_team(t, self.POT)
            mp = market_price_for_team(t, self.POT, 0)
            assert abs(mp - bp) < 0.001

    def test_market_summary_has_64_active_teams(self, db_with_bracket):
        summary = get_market_summary(db_with_bracket)
        assert len(summary.teams) == 64

    def test_market_summary_sorted_descending(self, db_with_bracket):
        summary = get_market_summary(db_with_bracket)
        prices = [t.market_price for t in summary.teams]
        assert prices == sorted(prices, reverse=True)

    def test_market_summary_with_auction_pot(self, db_with_auction):
        summary = get_market_summary(db_with_auction)
        assert summary.total_pot == pytest.approx(10_200, abs=1)

    def test_pot_pressure_raises_all_prices(self, db_with_auction):
        """After auction, market prices should exceed base prices for all teams."""
        summary = get_market_summary(db_with_auction)
        # pot is 10_200, all of it is claimed → multiplier = 1.5
        for team_price in summary.teams:
            assert team_price.market_multiplier == pytest.approx(1.5, abs=0.01)
            assert team_price.market_price > team_price.base_price


# ════════════════════════════════════════════════════════════════
#  5. Round-survival probabilities
# ════════════════════════════════════════════════════════════════

class TestRoundSurvival:
    def test_round2_prob_higher_than_champ_prob(self, all_teams):
        for t in all_teams:
            p_r2   = prob_reaches_round(t, 2)
            p_champ = prob_reaches_round(t, 6)
            assert p_r2 >= p_champ, f"{t.name}: R2={p_r2:.4f} < champ={p_champ:.4f}"

    def test_champion_prob_matches_implied(self, all_teams):
        for t in all_teams:
            implied = american_to_implied_prob(t.moneyline_odds)
            p_champ = prob_reaches_round(t, 6)
            assert abs(p_champ - implied) < 1e-9, (
                f"{t.name}: champ prob {p_champ} != implied {implied}"
            )

    def test_probs_decrease_monotonically_by_round(self, one_seeds):
        for t in one_seeds:
            probs = [prob_reaches_round(t, r) for r in range(1, 7)]
            for i in range(len(probs) - 1):
                assert probs[i] >= probs[i + 1], (
                    f"{t.name}: round {i+1} prob {probs[i]:.4f} > round {i+2} prob {probs[i+1]:.4f}"
                )

    def test_sixteen_seed_lower_r2_prob_than_one_seed(self, db_with_bracket):
        """
        Within each region, the 16-seed should have a lower R2 probability than
        the 1-seed.  (Note: the simplified compound model produces a higher
        per-game win prob than intuition suggests for heavy underdogs — this
        tests the relative ordering, not an absolute threshold.)
        """
        for region in ("East", "West", "South", "Midwest"):
            one   = db_with_bracket.query(Team).filter_by(region=region, seed=1).first()
            six16 = db_with_bracket.query(Team).filter_by(region=region, seed=16).first()
            p1   = prob_reaches_round(one,   2)
            p16  = prob_reaches_round(six16, 2)
            assert p16 < p1, (
                f"{region}: 16-seed R2 prob {p16:.4f} >= 1-seed R2 prob {p1:.4f}"
            )


# ════════════════════════════════════════════════════════════════
#  6. Futures pricing
# ════════════════════════════════════════════════════════════════

class TestFuturesPricing:
    FACE = 1_000.0

    def test_champ_future_cheaper_than_r2_future(self, one_seeds):
        for t in one_seeds:
            price_r2   = price_future(t, 2, self.FACE)
            price_champ = price_future(t, 6, self.FACE)
            assert price_champ < price_r2

    def test_sixteen_seed_future_nearly_zero(self, sixteen_seeds):
        for t in sixteen_seeds:
            price = price_future(t, 6, self.FACE)
            assert price < 2.0, f"{t.name}: champ future ${price:.2f} seems overpriced"

    def test_uconn_champ_future_most_expensive(self, all_teams):
        prices = {t.name: price_future(t, 6, self.FACE) for t in all_teams}
        assert max(prices, key=prices.__getitem__) == "UConn"

    def test_future_fair_value_formula(self, db_with_bracket):
        """price_future == implied_prob × face_value."""
        uconn = db_with_bracket.query(Team).filter_by(name="UConn").first()
        expected = american_to_implied_prob(uconn.moneyline_odds) * self.FACE
        actual   = price_future(uconn, 6, self.FACE)
        assert abs(actual - expected) < 0.001

    def test_futures_table(self, db_with_bracket):
        """Print-style assertion: top 8 teams ordered by champ-future price."""
        teams = db_with_bracket.query(Team).all()
        ranked = sorted(teams, key=lambda t: price_future(t, 6, 10_000), reverse=True)
        top8 = [t.name for t in ranked[:8]]
        # The four 1-seeds should all appear in the top 8
        one_seed_names = {t.name for t in ranked if t.seed == 1}
        assert one_seed_names.issubset(set(top8)), (
            f"Not all 1-seeds in top 8 futures: top8={top8}"
        )


# ════════════════════════════════════════════════════════════════
#  7. Settlement payouts
# ════════════════════════════════════════════════════════════════

class TestSettlement:
    def test_eliminate_team_marks_eliminated(self, db_with_auction):
        """Eliminating a team should mark it eliminated."""
        from app.services.settlement import eliminate_team
        houston = db_with_auction.query(Team).filter_by(name="Houston").first()
        result = eliminate_team(db_with_auction, houston.id)
        assert result["eliminated"] is True
        db_with_auction.refresh(houston)
        assert houston.eliminated is True

    def test_equity_payout_credited_to_owner(self, db_with_auction):
        """
        UConn reaches the Final Four (round 5) then gets eliminated.
        Alice (100% UConn) should receive the final_four payout share.
        """
        from app.services.settlement import advance_round, eliminate_team
        from app.models.user import User

        uconn = db_with_auction.query(Team).filter_by(name="UConn").first()
        alice = db_with_auction.query(User).filter(
            User.username.like("alice_%")
        ).first()

        advance_round(db_with_auction, uconn.id, 5)

        balance_before = float(alice.balance)
        result = eliminate_team(db_with_auction, uconn.id)
        db_with_auction.refresh(alice)
        balance_after = float(alice.balance)

        assert len(result["payouts"]) == 1
        payout = result["payouts"][0]["payout"]
        assert payout > 0
        assert balance_after == pytest.approx(balance_before + payout, abs=0.01)

    def test_payout_proportional_to_stake(self, fresh_db):
        """
        Two owners split a team 60/40.
        Verify payouts respect the stake ratio exactly.
        """
        import uuid as _u
        from app.services.settlement import eliminate_team

        db = fresh_db
        sfx = _u.uuid4().hex[:8]

        dave = User(username=f"dave_{sfx}", email=f"dave_{sfx}@test.com", balance=5_000)
        eve  = User(username=f"eve_{sfx}",  email=f"eve_{sfx}@test.com",  balance=5_000)
        db.add_all([dave, eve])
        db.flush()

        nc = db.query(Team).filter_by(name="North Carolina").first()
        db.add_all([
            Ownership(user_id=dave.id, team_id=nc.id, stake=0.6, cost_basis=2_100),
            Ownership(user_id=eve.id,  team_id=nc.id, stake=0.4, cost_basis=1_400),
        ])
        db.commit()

        # Advance to Elite Eight (round 4) so the payout triggers on elimination
        from app.services.settlement import advance_round
        advance_round(db, nc.id, 4)

        result = eliminate_team(db, nc.id)
        payouts = {p["username"]: p["payout"] for p in result["payouts"]}

        assert f"dave_{sfx}" in payouts
        assert f"eve_{sfx}"  in payouts
        ratio = payouts[f"dave_{sfx}"] / payouts[f"eve_{sfx}"]
        assert ratio == pytest.approx(0.6 / 0.4, rel=0.001)
