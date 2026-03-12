import uuid
from datetime import datetime

from sqlalchemy import DateTime, Numeric, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    username: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    # Cash balance available to bid/buy assets
    balance: Mapped[float] = mapped_column(Numeric(12, 2), default=0.0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    ownerships: Mapped[list["Ownership"]] = relationship("Ownership", back_populates="user")
    assets: Mapped[list["Asset"]] = relationship("Asset", back_populates="owner")
    transactions: Mapped[list["Transaction"]] = relationship("Transaction", back_populates="user")
