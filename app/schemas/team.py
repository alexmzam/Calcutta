import uuid
from datetime import datetime

from pydantic import BaseModel, field_validator


class TeamCreate(BaseModel):
    name: str
    seed: int
    region: str
    moneyline_odds: int

    @field_validator("seed")
    @classmethod
    def seed_in_range(cls, v: int) -> int:
        if not 1 <= v <= 16:
            raise ValueError("seed must be between 1 and 16")
        return v

    @field_validator("region")
    @classmethod
    def valid_region(cls, v: str) -> str:
        valid = {"East", "West", "South", "Midwest"}
        if v not in valid:
            raise ValueError(f"region must be one of {valid}")
        return v


class TeamRead(BaseModel):
    id: uuid.UUID
    name: str
    seed: int
    region: str
    moneyline_odds: int
    implied_probability: float
    current_round: int
    eliminated: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class TeamUpdate(BaseModel):
    moneyline_odds: int | None = None
    current_round: int | None = None
    eliminated: bool | None = None
