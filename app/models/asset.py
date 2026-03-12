import uuid
from datetime import datetime
from enum import Enum

from sqlalchemy import DateTime, Enum as SAEnum, ForeignKey, Numeric, String, Integer, Boolean, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class AssetType(str, Enum):
    EQUITY = "equity"          # Primary stake in a team (classic Calcutta ownership)
    BUYBACK = "buyback"        # Owner sells stake back to the pot/market
    SPLIT = "split"            # P2P transfer of a partial stake
    FUTURE = "future"          # Team reaches a specific round (binary payout)
    DERIVATIVE = "derivative"  # Options-style contract on team performance


class AssetStatus(str, Enum):
    LISTED = "listed"        # Available to purchase on the market
    SOLD = "sold"            # Purchased / transferred
    EXPIRED = "expired"      # Team eliminated; contract worthless
    SETTLED = "settled"      # Paid out


class Asset(Base):
    """
    A tradeable instrument tied to a team's tournament outcome.

    - EQUITY: a fractional stake being offered for sale
    - BUYBACK: the original owner buying back their own stake from the market
    - SPLIT: direct P2P sale of a partial stake
    - FUTURE: bet that a team reaches a target_round (pays face_value if hit)
    - DERIVATIVE: options-style contract with a strike_round threshold
    """

    __tablename__ = "assets"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    asset_type: Mapped[AssetType] = mapped_column(SAEnum(AssetType), nullable=False)
    status: Mapped[AssetStatus] = mapped_column(SAEnum(AssetStatus), default=AssetStatus.LISTED, nullable=False)

    team_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("teams.id"), nullable=False)
    owner_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)

    # For EQUITY / SPLIT / BUYBACK: the fractional stake being sold (0.0 – 1.0)
    stake: Mapped[float | None] = mapped_column(Numeric(7, 6), nullable=True)

    # Asking price set by the seller (or implied by the pricing engine)
    ask_price: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)

    # For FUTURE / DERIVATIVE: the round threshold (1-6) that triggers payout
    target_round: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # For FUTURE: fixed payout if target_round is reached
    face_value: Mapped[float | None] = mapped_column(Numeric(12, 2), nullable=True)

    # Whether this asset auto-settles when target_round is reached
    auto_settle: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    description: Mapped[str | None] = mapped_column(String(512), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())

    team: Mapped["Team"] = relationship("Team", back_populates="assets")
    owner: Mapped["User"] = relationship("User", back_populates="assets")
    transactions: Mapped[list["Transaction"]] = relationship("Transaction", back_populates="asset")
