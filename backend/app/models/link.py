# backend/app/models/link.py
# SQLAlchemy model for the `link` table, plus the sequence used to make Short Codes.
from datetime import datetime

from sqlalchemy import DateTime, Sequence, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.constants.links import LENGTH
from app.models.base import Base

# Counter that makes every Short Code hash input unique (ADR 0002).
short_code_counter = Sequence("short_code_counter", metadata=Base.metadata)


class Link(Base):
    __tablename__ = "link"

    # The Short Code is unique and never null, so it is the primary key (no separate id column).
    # account_id and click_count are added by a later migration (ticket 06).
    short_code: Mapped[str] = mapped_column(String(LENGTH), primary_key=True)
    destination_url: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    # Expiry: set only for anonymous Short Links, null means it never expires.
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
