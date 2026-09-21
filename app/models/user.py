"""
User model — represents an authenticated CogniSpend user.

Stores identity, display preferences, and preferred currency.
All other domain entities reference back to this table via user_id FK.
"""

import uuid
from datetime import datetime

from sqlalchemy import String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class User(Base):
    """Application user with profile and spending data."""

    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )
    email: Mapped[str] = mapped_column(
        String(320),
        unique=True,
        index=True,
        nullable=False,
    )
    display_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    currency: Mapped[str] = mapped_column(
        String(3),
        nullable=False,
        default="INR",
        comment="ISO 4217 currency code",
    )
    password_hash: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        default=None,
        comment="bcrypt hash; NULL for legacy users who have not set a password",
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
    financial_profiles: Mapped[list["FinancialProfile"]] = relationship(
        "FinancialProfile",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    recurring_commitments: Mapped[list["RecurringCommitment"]] = relationship(
        "RecurringCommitment",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    savings_goals: Mapped[list["SavingsGoal"]] = relationship(
        "SavingsGoal",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    purchase_items: Mapped[list["PurchaseItem"]] = relationship(
        "PurchaseItem",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    recommendations: Mapped[list["Recommendation"]] = relationship(
        "Recommendation",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    alerts: Mapped[list["Alert"]] = relationship(
        "Alert",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
