"""
RecurringCommitment model — ongoing financial obligations.

Covers rent, subscriptions, loan EMIs, insurance premiums, etc.
The ``monthly_equivalent`` field normalises quarterly/annual amounts
so the financial-profile aggregation can sum them directly.
"""

import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Boolean, Date, ForeignKey, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class RecurringCommitment(Base):
    """A recurring financial obligation for a user."""

    __tablename__ = "recurring_commitments"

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
    amount: Mapped[Decimal] = mapped_column(
        Numeric(precision=12, scale=2),
        nullable=False,
    )
    frequency: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        comment="'monthly' | 'quarterly' | 'annual'",
    )
    monthly_equivalent: Mapped[Decimal] = mapped_column(
        Numeric(precision=12, scale=2),
        nullable=False,
        comment="Amount normalised to a per-month value",
    )
    category: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        comment="'rent' | 'subscription' | 'loan' | 'insurance' | 'other'",
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
    )
    start_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
    )
    end_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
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
        back_populates="recurring_commitments",
    )
