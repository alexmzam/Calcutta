import uuid
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.auction import AuctionBid, AuctionBidRead, PotState
from app.schemas.ownership import OwnershipRead
from app.services import auction as auction_svc
from app.services.pricing import get_market_summary
from app.models.ownership import Ownership
from app.models.team import Team

router = APIRouter(prefix="/auction", tags=["auction"])


@router.get("/bids", response_model=list[dict])
def list_bids():
    """Return all currently active (leading) bids."""
    return auction_svc.list_all_bids()


@router.post("/bid", response_model=dict)
def place_bid(payload: AuctionBid, db: Session = Depends(get_db)):
    """Place or raise a bid on a team during the Calcutta auction."""
    return auction_svc.place_bid(db, payload.user_id, payload.team_id, payload.amount)


@router.post("/close/{team_id}", response_model=OwnershipRead)
def close_auction(team_id: uuid.UUID, db: Session = Depends(get_db)):
    """
    Finalize the auction for a specific team.
    Awards ownership to the highest bidder and deducts their balance.
    """
    return auction_svc.close_auction_for_team(db, team_id)


@router.get("/pot", response_model=PotState)
def pot_state(db: Session = Depends(get_db)):
    """Current state of the pot: total, per-team equity summary."""
    summary = get_market_summary(db)
    ownerships = db.query(Ownership).all()

    # Build per-team breakdown
    team_map: dict[str, dict] = {}
    for o in ownerships:
        tid = str(o.team_id)
        if tid not in team_map:
            team = db.get(Team, o.team_id)
            team_map[tid] = {
                "team_id": tid,
                "team_name": team.name if team else "Unknown",
                "total_stake_claimed": 0.0,
                "owners": [],
            }
        team_map[tid]["total_stake_claimed"] += float(o.stake)
        team_map[tid]["owners"].append({
            "user_id": str(o.user_id),
            "stake": float(o.stake),
            "cost_basis": float(o.cost_basis),
        })

    return PotState(
        total_pot=summary.total_pot,
        team_count=len(team_map),
        auction_closed=len(auction_svc.list_all_bids()) == 0,
        breakdown=list(team_map.values()),
    )
