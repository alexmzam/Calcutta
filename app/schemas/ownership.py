import uuid
from datetime import datetime

from pydantic import BaseModel


class OwnershipRead(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    team_id: uuid.UUID
    stake: float
    cost_basis: float
    updated_at: datetime

    model_config = {"from_attributes": True}
