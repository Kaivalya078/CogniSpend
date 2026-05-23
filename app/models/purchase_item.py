"""
PurchaseItem model — an item the user is considering purchasing.

Captures the item's category, target price, urgency, and user-assigned
priority.  Linked to PriceSnapshot history and Recommendation verdicts.
"""

import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import Boolean, ForeignKey, Integer, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class PurchaseItem(Base):
    """A prospective purchase being evaluated by the user."""

    __tablename__ = "purchase_items"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    category: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        comment=(
            "'electronics' | 'furniture' | 'travel' | 'clothing' "
            "| 'health' | 'education' | 'other'"
        ),
    )
    target_price: Mapped[Decimal] = mapped_column(
        Numeric(precision=12, scale=2),
        nullable=False,
    )
    current_best_price: Mapped[Decimal | None] = mapped_column(
        Numeric(precision=12, scale=2),
        nullable=True,
    )
    url: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    user_priority: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        comment="1-5 scale (1 = lowest, 5 = highest)",
    )
    urgency: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        comment="'low' | 'medium' | 'high' | 'critical'",
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        nullable=False,
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    # ------------------------------------------------------------------
    # Relationships
    # ------------------------------------------------------------------
    user: Mapped["User"] = relationship(
        "User",
        back_populates="purchase_items",
    )
    price_snapshots: Mapped[list["PriceSnapshot"]] = relationship(
        "PriceSnapshot",
        back_populates="purchase_item",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    recommendations: Mapped[list["Recommendation"]] = relationship(
        "Recommendation",
        back_populates="purchase_item",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
