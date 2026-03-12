import uuid
from datetime import datetime

from pydantic import BaseModel


class AuctionBid(BaseModel):
    user_id: uuid.UUID
    team_id: uuid.UUID
    amount: float       # Total bid for 100% of the team


class AuctionBidRead(BaseModel):
    user_id: uuid.UUID
    team_id: uuid.UUID
    amount: float
    placed_at: datetime


class PotState(BaseModel):
    total_pot: float
    team_count: int
    auction_closed: bool
    breakdown: list[dict]   # per-team equity summary
