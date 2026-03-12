import uuid
from datetime import datetime

from sqlalchemy import DateTime, Integer, Numeric, String, Boolean, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Team(Base):
    """An NCAA tournament team."""

    __tablename__ = "teams"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    seed: Mapped[int] = mapped_column(Integer, nullable=False)
    region: Mapped[str] = mapped_column(String(32), nullable=False)  # East, West, South, Midwest

    # Sportsbook moneyline odds (American format, e.g. -150, +300)
    # Used as the baseline for initial auction pricing
    moneyline_odds: Mapped[int] = mapped_column(Integer, nullable=False)

    # Current round (0=not yet played, 1=R64, 2=R32, 3=S16, 4=E8, 5=F4, 6=Champion)
    current_round: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    eliminated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())

    ownerships: Mapped[list["Ownership"]] = relationship("Ownership", back_populates="team")
    assets: Mapped[list["Asset"]] = relationship("Asset", back_populates="team")

    @property
    def implied_probability(self) -> float:
        """Convert American moneyline odds to implied win probability."""
        if self.moneyline_odds < 0:
            return (-self.moneyline_odds) / (-self.moneyline_odds + 100)
        else:
            return 100 / (self.moneyline_odds + 100)
