import uuid
from datetime import datetime
from enum import Enum

from sqlalchemy import DateTime, Enum as SAEnum, ForeignKey, Numeric, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class TransactionType(str, Enum):
    AUCTION_BID = "auction_bid"       # Initial Calcutta auction purchase
    MARKET_BUY = "market_buy"         # Secondary market purchase of an asset
    BUYBACK = "buyback"               # Owner buys stake back from pot
    SPLIT = "split"                   # P2P stake transfer
    FUTURE_PURCHASE = "future_purchase"
    DERIVATIVE_PURCHASE = "derivative_purchase"
    PAYOUT = "payout"                 # Settlement payout to equity holder
    FUTURE_SETTLE = "future_settle"   # Future contract settled
    DEPOSIT = "deposit"               # User funds their account
    WITHDRAWAL = "withdrawal"


class Transaction(Base):
    """Immutable audit log of every financial event in the marketplace."""

    __tablename__ = "transactions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    transaction_type: Mapped[TransactionType] = mapped_column(SAEnum(TransactionType), nullable=False)

    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    team_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("teams.id"), nullable=True)
    asset_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("assets.id"), nullable=True)

    # Positive = money in to user, negative = money out
    amount: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)

    # Snapshot of stake involved (if applicable)
    stake: Mapped[float | None] = mapped_column(Numeric(7, 6), nullable=True)

    notes: Mapped[str | None] = mapped_column(String(512), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    user: Mapped["User"] = relationship("User", back_populates="transactions")
    asset: Mapped["Asset | None"] = relationship("Asset", back_populates="transactions")
