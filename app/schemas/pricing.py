import uuid
from pydantic import BaseModel


class TeamPrice(BaseModel):
    team_id: uuid.UUID
    team_name: str
    seed: int
    implied_probability: float
    base_price: float           # Price derived purely from odds
    market_price: float         # Base price adjusted for pot pressure
    total_pot: float
    market_multiplier: float


class MarketSummary(BaseModel):
    total_pot: float
    teams: list[TeamPrice]
