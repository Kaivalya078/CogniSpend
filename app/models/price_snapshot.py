"""
PriceSnapshot model — historical price observation for a purchase item.

Each snapshot records a price, its source (manual entry, URL scrape, or
API), and the date it was observed.  Used to build price-trend charts
and detect favourable buying windows.
"""

import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Date, ForeignKey, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class PriceSnapshot(Base):
    """A single price observation for a purchase item."""

    __tablename__ = "price_snapshots"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )
    purchase_item_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("purchase_items.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    price: Mapped[Decimal] = mapped_column(
        Numeric(precision=12, scale=2),
        nullable=False,
    )
    source: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        comment="'manual' | 'url' | 'api'",
    )
    notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    observed_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        nullable=False,
        server_default=func.now(),
    )

    # ------------------------------------------------------------------
    # Relationships
    # ------------------------------------------------------------------
    purchase_item: Mapped["PurchaseItem"] = relationship(
        "PurchaseItem",
        back_populates="price_snapshots",
    )
