import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Numeric, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Ownership(Base):
    """
    Fractional equity stake in a team.
    A user can own anywhere from 0% to 100% of a team's pot share.
    Multiple users can co-own a team (stakes must sum to <= 100%).
    """

    __tablename__ = "ownerships"
    __table_args__ = (UniqueConstraint("user_id", "team_id", name="uq_user_team"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    team_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("teams.id"), nullable=False)

    # Equity share as a decimal (0.0 – 1.0 representing 0% – 100%)
    stake: Mapped[float] = mapped_column(Numeric(7, 6), nullable=False)

    # Total cost basis: what this user paid to acquire this stake
    cost_basis: Mapped[float] = mapped_column(Numeric(12, 2), default=0.0, nullable=False)

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())

    user: Mapped["User"] = relationship("User", back_populates="ownerships")
    team: Mapped["Team"] = relationship("Team", back_populates="ownerships")
