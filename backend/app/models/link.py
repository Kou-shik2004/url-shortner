# backend/app/models/link.py
# SQLAlchemy model for the `link` table, plus the sequence used to make Short Codes.
from datetime import datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, Index, Sequence, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.constants.links import LENGTH
from app.models.base import Base

# Counter that makes every Short Code hash input unique (ADR 0002).
short_code_counter = Sequence("short_code_counter", metadata=Base.metadata)


class Link(Base):
    __tablename__ = "link"
    # Serves the list of an Account's Short Links: filter by account_id, newest created_at first.
    __table_args__ = (Index("link_account_id_idx", "account_id", "created_at"),)

    # The Short Code is unique and never null, so it is the primary key (no separate id column).
    short_code: Mapped[str] = mapped_column(String(LENGTH), primary_key=True)
    destination_url: Mapped[str] = mapped_column(Text)
    # The owner Account; null for an anonymous Short Link. RESTRICT: see migration 0006.
    account_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("account.id", ondelete="RESTRICT")
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    # Expiry: set only for anonymous Short Links, null means it never expires.
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Clicks already flushed by flush_click_counts; pending Clicks are in the general Redis.
    click_count: Mapped[int] = mapped_column(BigInteger, server_default="0")
