"""
Auction service — handles the initial Calcutta auction phase.

Flow:
  1. Admin seeds teams into the DB.
  2. Auction is open: users submit bids for a team (full 100% stake).
  3. Highest bid wins the team. The bid amount enters the pot.
  4. Auction closes; post-auction secondary market opens (assets/splits/futures).

In a live Calcutta, bids are verbal and real-time. Here we model it as a
last-price-wins auction: submitting a bid records it, and the current highest
bidder "leads" the auction for a team. When the auction is finalized
(POST /auction/close/{team_id}), the leading bidder wins.
"""

import uuid
from sqlalchemy.orm import Session
from fastapi import HTTPException

from app.models.team import Team
from app.models.user import User
from app.models.ownership import Ownership
from app.models.transaction import Transaction, TransactionType
from app.services.pricing import base_price_for_team


# In-memory bid store: team_id → {user_id, amount}
# In production this would be a DB table (bids table) for persistence.
_active_bids: dict[str, dict] = {}


def get_leading_bid(team_id: uuid.UUID) -> dict | None:
    return _active_bids.get(str(team_id))


def place_bid(db: Session, user_id: uuid.UUID, team_id: uuid.UUID, amount: float) -> dict:
    """
    Place or raise a bid on a team.
    - Amount must exceed current leading bid.
    - User must have sufficient balance.
    """
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    team = db.get(Team, team_id)
    if not team:
        raise HTTPException(status_code=404, detail="Team not found")
    if team.eliminated:
        raise HTTPException(status_code=400, detail="Team has been eliminated")

    current = _active_bids.get(str(team_id))
    if current and amount <= current["amount"]:
        raise HTTPException(
            status_code=400,
            detail=f"Bid must exceed current leading bid of ${current['amount']:.2f}",
        )

    if float(user.balance) < amount:
        raise HTTPException(status_code=400, detail="Insufficient balance")

    _active_bids[str(team_id)] = {
        "user_id": str(user_id),
        "team_id": str(team_id),
        "amount": amount,
    }

    return _active_bids[str(team_id)]


def close_auction_for_team(db: Session, team_id: uuid.UUID) -> Ownership:
    """
    Finalize the auction for a team: award full ownership to the leading bidder.
    Deducts the bid amount from the winner's balance and records the transaction.
    """
    team = db.get(Team, team_id)
    if not team:
        raise HTTPException(status_code=404, detail="Team not found")

    bid = _active_bids.get(str(team_id))
    if not bid:
        raise HTTPException(status_code=400, detail="No bids found for this team")

    user_id = uuid.UUID(bid["user_id"])
    amount = bid["amount"]

    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Winning bidder not found")

    if float(user.balance) < amount:
        raise HTTPException(status_code=400, detail="Winner has insufficient balance to complete purchase")

    # Deduct from winner's balance
    user.balance = float(user.balance) - amount

    # Create or update ownership record (100% stake)
    existing = db.query(Ownership).filter_by(user_id=user_id, team_id=team_id).first()
    if existing:
        existing.stake = 1.0
        existing.cost_basis = float(existing.cost_basis) + amount
        ownership = existing
    else:
        ownership = Ownership(
            user_id=user_id,
            team_id=team_id,
            stake=1.0,
            cost_basis=amount,
        )
        db.add(ownership)

    # Audit log
    txn = Transaction(
        transaction_type=TransactionType.AUCTION_BID,
        user_id=user_id,
        team_id=team_id,
        amount=-amount,
        stake=1.0,
        notes=f"Won auction for {team.name} at ${amount:.2f}",
    )
    db.add(txn)
    db.commit()
    db.refresh(ownership)

    # Clear the active bid
    del _active_bids[str(team_id)]

    return ownership


def list_all_bids() -> list[dict]:
    return list(_active_bids.values())
