import uuid
from datetime import datetime

from pydantic import BaseModel, model_validator

from app.models.asset import AssetType, AssetStatus


class AssetCreate(BaseModel):
    asset_type: AssetType
    team_id: uuid.UUID
    stake: float | None = None          # Required for EQUITY, SPLIT, BUYBACK
    ask_price: float | None = None      # If None, pricing engine sets it
    target_round: int | None = None     # Required for FUTURE, DERIVATIVE
    face_value: float | None = None     # Required for FUTURE
    description: str | None = None

    @model_validator(mode="after")
    def validate_fields(self) -> "AssetCreate":
        if self.asset_type in (AssetType.EQUITY, AssetType.SPLIT, AssetType.BUYBACK):
            if self.stake is None or not 0 < self.stake <= 1.0:
                raise ValueError(f"{self.asset_type} requires a stake between 0 and 1")
        if self.asset_type in (AssetType.FUTURE, AssetType.DERIVATIVE):
            if self.target_round is None or not 1 <= self.target_round <= 6:
                raise ValueError(f"{self.asset_type} requires a target_round between 1 and 6")
        if self.asset_type == AssetType.FUTURE and self.face_value is None:
            raise ValueError("FUTURE requires a face_value")
        return self


class AssetRead(BaseModel):
    id: uuid.UUID
    asset_type: AssetType
    status: AssetStatus
    team_id: uuid.UUID
    owner_id: uuid.UUID
    stake: float | None
    ask_price: float
    target_round: int | None
    face_value: float | None
    description: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class AssetPurchase(BaseModel):
    buyer_id: uuid.UUID
