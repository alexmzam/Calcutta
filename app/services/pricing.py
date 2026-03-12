"""
Pricing engine for the Calcutta marketplace.

Core formula:
  implied_prob  = f(moneyline_odds)          # American odds → probability
  base_price    = implied_prob * total_pot   # Fair value given pot size
  market_price  = base_price * multiplier    # Adjusted for demand pressure

Market multiplier:
  Driven by how much of the pot is already claimed (auction pressure).
  - Early in the auction (little claimed) multiplier ≈ 1.0
  - As the pot fills and high-seed equity gets locked up, popular teams
    get a demand premium on remaining liquid stakes.

For futures/derivatives, price = implied_prob_of_reaching_round * face_value.
Round survival probabilities are estimated by compounding per-game win probs
derived from the current moneyline odds (simplified model).
"""

import math
from sqlalchemy.orm import Session

from app.models.team import Team
from app.models.ownership import Ownership
from app.schemas.pricing import TeamPrice, MarketSummary


# ---------------------------------------------------------------------------
# Odds helpers
# ---------------------------------------------------------------------------

def american_to_implied_prob(moneyline: int) -> float:
    """Convert American moneyline to implied win probability (0–1)."""
    if moneyline < 0:
        return (-moneyline) / (-moneyline + 100)
    return 100 / (moneyline + 100)


def implied_prob_to_american(prob: float) -> int:
    """Convert implied probability back to American moneyline."""
    if prob <= 0 or prob >= 1:
        raise ValueError("Probability must be strictly between 0 and 1")
    if prob >= 0.5:
        return round(-prob / (1 - prob) * 100)
    return round((1 - prob) / prob * 100)


# ---------------------------------------------------------------------------
# Round survival probability
# ---------------------------------------------------------------------------

# Number of wins needed to reach each round from the start
WINS_TO_REACH: dict[int, int] = {
    1: 0,  # Already in R64
    2: 1,  # Win 1 game
    3: 2,
    4: 3,
    5: 4,
    6: 5,  # Champion
}


def prob_reaches_round(team: Team, target_round: int) -> float:
    """
    Estimate the probability a team survives to `target_round`.

    This uses a simplified model: the team's per-game win probability is
    approximated as their overall championship implied probability raised to
    the power of (1 / wins_needed_to_win_it_all), then compounded for the
    number of wins needed to reach the target round.

    A more sophisticated implementation would use round-by-round matchup
    data; this model is a reasonable starting point.
    """
    if target_round <= team.current_round:
        return 1.0  # Already there or past it
    if team.eliminated:
        return 0.0

    wins_to_champ = WINS_TO_REACH[6] - WINS_TO_REACH[team.current_round]
    wins_needed = WINS_TO_REACH[target_round] - WINS_TO_REACH[team.current_round]

    if wins_to_champ == 0:
        return 1.0

    champ_prob = american_to_implied_prob(team.moneyline_odds)
    # Per-game win prob implied by the championship probability
    per_game_prob = champ_prob ** (1 / wins_to_champ)
    return per_game_prob ** wins_needed


# ---------------------------------------------------------------------------
# Pot-pressure market multiplier
# ---------------------------------------------------------------------------

def market_multiplier(total_pot: float, claimed_pot: float) -> float:
    """
    Returns a multiplier > 1 when demand is high relative to pot size.

    Logic:
      - claim_ratio = fraction of pot already locked in ownership
      - As more of the pot is claimed, remaining liquid equity gets scarcer
        and commands a premium.
      - multiplier = 1 + 0.5 * claim_ratio  (max ≈ 1.5 when fully claimed)
    """
    if total_pot == 0:
        return 1.0
    claim_ratio = min(claimed_pot / total_pot, 1.0)
    return 1.0 + 0.5 * claim_ratio


# ---------------------------------------------------------------------------
# Core pricing functions
# ---------------------------------------------------------------------------

def base_price_for_team(team: Team, total_pot: float) -> float:
    """Fair-value price for 100% equity in a team based on odds and pot size."""
    return american_to_implied_prob(team.moneyline_odds) * total_pot


def market_price_for_team(team: Team, total_pot: float, claimed_pot: float) -> float:
    """Market-adjusted price for 100% equity in a team."""
    bp = base_price_for_team(team, total_pot)
    mult = market_multiplier(total_pot, claimed_pot)
    return bp * mult


def price_future(team: Team, target_round: int, face_value: float) -> float:
    """Fair-value ask price for a FUTURE contract."""
    prob = prob_reaches_round(team, target_round)
    return prob * face_value


def price_derivative(team: Team, target_round: int, total_pot: float, payout_share: float) -> float:
    """
    Fair-value ask price for a DERIVATIVE (options-style).
    payout_share: fraction of the pot that would be awarded if team reaches target_round.
    """
    prob = prob_reaches_round(team, target_round)
    return prob * payout_share * total_pot


# ---------------------------------------------------------------------------
# Market summary
# ---------------------------------------------------------------------------

def get_market_summary(db: Session) -> MarketSummary:
    """Compute current pricing for all active teams."""
    teams = db.query(Team).filter(Team.eliminated == False).all()

    # Total pot = sum of all cost_basis across all ownerships
    claimed_pot = db.query(
        Ownership
    ).with_entities(
        Ownership.cost_basis
    ).all()
    total_claimed = sum(float(row[0]) for row in claimed_pot)
    # Total pot is approximated as the sum of all auction bids / cost basis paid
    total_pot = total_claimed

    prices: list[TeamPrice] = []
    for team in teams:
        bp = base_price_for_team(team, total_pot) if total_pot > 0 else 0.0
        mult = market_multiplier(total_pot, total_claimed)
        mp = bp * mult
        prices.append(TeamPrice(
            team_id=team.id,
            team_name=team.name,
            seed=team.seed,
            implied_probability=round(american_to_implied_prob(team.moneyline_odds), 4),
            base_price=round(bp, 2),
            market_price=round(mp, 2),
            total_pot=round(total_pot, 2),
            market_multiplier=round(mult, 4),
        ))

    # Sort by market price descending (favorites first)
    prices.sort(key=lambda p: p.market_price, reverse=True)

    return MarketSummary(total_pot=round(total_pot, 2), teams=prices)
