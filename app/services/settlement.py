"""
Settlement service — distributes pot winnings and settles futures/derivatives.

Called after each tournament round completes:
  1. Eliminate losing teams (mark eliminated=True, expire their assets).
  2. Settle any FUTURE contracts whose target_round was just reached.
  3. Settle DERIVATIVE contracts likewise.
  4. On tournament completion: distribute the pot to equity holders.

Payout structure (configurable in settings):
  champion    → 40% of pot
  runner_up   → 20% of pot
  final_four  → 10% each (×2 teams = 20%)
  elite_eight →  5% each (×4 teams = 20%)
"""

import uuid
from sqlalchemy.orm import Session
from fastapi import HTTPException

from app.config import settings
from app.models.asset import Asset, AssetType, AssetStatus
from app.models.ownership import Ownership
from app.models.team import Team
from app.models.transaction import Transaction, TransactionType
from app.models.user import User


ROUND_NAMES: dict[int, str] = {
    1: "R64",
    2: "R32",
    3: "S16",
    4: "elite_eight",
    5: "final_four",
    6: "champion",
}

# Teams that lose in a given round (i.e., they reached it but didn't advance)
LOSER_ROUND_TO_PAYOUT_KEY: dict[int, str | None] = {
    1: None,            # Lost in R64 → no payout
    2: None,            # Lost in R32 → no payout
    3: None,            # Lost in S16 → no payout
    4: "elite_eight",   # Lost in E8 (reached E8)
    5: "final_four",    # Lost in F4 (reached F4)
    6: "runner_up",     # Lost in championship (runner-up)
}


def _total_pot(db: Session) -> float:
    rows = db.query(Ownership.cost_basis).all()
    return sum(float(r[0]) for r in rows)


def advance_round(db: Session, team_id: uuid.UUID, new_round: int) -> Team:
    """Mark a team as having advanced to a new round and settle any triggered contracts."""
    team = db.get(Team, team_id)
    if not team:
        raise HTTPException(status_code=404, detail="Team not found")
    if team.eliminated:
        raise HTTPException(status_code=400, detail="Team already eliminated")

    team.current_round = new_round
    db.commit()

    # Settle futures/derivatives that trigger on reaching this round
    _settle_contracts_for_round(db, team, new_round)

    return team


def eliminate_team(db: Session, team_id: uuid.UUID) -> dict:
    """
    Eliminate a team:
      - Mark as eliminated
      - Expire all open assets for this team
      - Award equity payout if the team reached a payout threshold
    """
    team = db.get(Team, team_id)
    if not team:
        raise HTTPException(status_code=404, detail="Team not found")
    if team.eliminated:
        raise HTTPException(status_code=400, detail="Team already eliminated")

    team.eliminated = True

    # Expire all still-listed assets for this team
    db.query(Asset).filter(
        Asset.team_id == team_id,
        Asset.status == AssetStatus.LISTED,
    ).update({"status": AssetStatus.EXPIRED})

    payouts = []
    payout_key = LOSER_ROUND_TO_PAYOUT_KEY.get(team.current_round)
    if payout_key and payout_key in settings.payout_structure:
        payouts = _pay_equity_holders(db, team, payout_key)

    db.commit()
    return {"team": team.name, "eliminated": True, "payouts": payouts}


def declare_champion(db: Session, team_id: uuid.UUID) -> dict:
    """Declare the tournament champion and pay out the champion share."""
    team = db.get(Team, team_id)
    if not team:
        raise HTTPException(status_code=404, detail="Team not found")

    team.current_round = 6
    team.eliminated = False  # Champion is not eliminated

    payouts = _pay_equity_holders(db, team, "champion")
    db.commit()
    return {"champion": team.name, "payouts": payouts}


def _pay_equity_holders(db: Session, team: Team, payout_key: str) -> list[dict]:
    """
    Distribute the payout_key share of the total pot to all equity holders
    proportional to their stake.
    """
    pot = _total_pot(db)
    share = settings.payout_structure.get(payout_key, 0.0)
    payout_pool = pot * share

    if payout_pool <= 0:
        return []

    ownerships = db.query(Ownership).filter_by(team_id=team.id).all()
    results = []

    for ownership in ownerships:
        user_payout = payout_pool * float(ownership.stake)
        if user_payout <= 0:
            continue

        user = db.get(User, ownership.user_id)
        if user:
            user.balance = float(user.balance) + user_payout
            db.add(Transaction(
                transaction_type=TransactionType.PAYOUT,
                user_id=user.id,
                team_id=team.id,
                amount=user_payout,
                stake=float(ownership.stake),
                notes=f"{payout_key} payout for {team.name} ({float(ownership.stake)*100:.1f}% stake)",
            ))
            results.append({
                "user_id": str(user.id),
                "username": user.username,
                "stake": float(ownership.stake),
                "payout": round(user_payout, 2),
            })

    return results


def _settle_contracts_for_round(db: Session, team: Team, reached_round: int):
    """Settle FUTURE and DERIVATIVE contracts triggered by reaching this round."""
    contracts = db.query(Asset).filter(
        Asset.team_id == team.id,
        Asset.target_round == reached_round,
        Asset.status == AssetStatus.SOLD,
        Asset.auto_settle == True,
    ).all()

    for contract in contracts:
        owner = db.get(User, contract.owner_id)
        if not owner:
            continue

        if contract.asset_type == AssetType.FUTURE and contract.face_value:
            payout = float(contract.face_value)
            txn_type = TransactionType.FUTURE_SETTLE
        elif contract.asset_type == AssetType.DERIVATIVE:
            # Derivative pays a % of the current pot
            pot = _total_pot(db)
            payout = pot * 0.05  # default 5% payout share
            txn_type = TransactionType.FUTURE_SETTLE
        else:
            continue

        owner.balance = float(owner.balance) + payout
        contract.status = AssetStatus.SETTLED

        db.add(Transaction(
            transaction_type=txn_type,
            user_id=owner.id,
            team_id=team.id,
            asset_id=contract.id,
            amount=payout,
            notes=f"Contract settled: {team.name} reached round {reached_round}",
        ))
