import uuid
from datetime import datetime

from pydantic import BaseModel, EmailStr


class UserCreate(BaseModel):
    username: str
    email: EmailStr
    initial_balance: float = 0.0


class UserRead(BaseModel):
    id: uuid.UUID
    username: str
    email: str
    balance: float
    created_at: datetime

    model_config = {"from_attributes": True}


class UserDeposit(BaseModel):
    amount: float
