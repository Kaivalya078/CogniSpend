"""
FinancialProfile model — point-in-time snapshot of a user's financial state.

Captures income, fixed expenses, savings metrics, and computed fields
like free cash-flow and emergency-buffer months.  The ``is_current`` flag
marks the active profile; older snapshots are kept for trend analysis.
"""

import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Boolean, Date, ForeignKey, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class FinancialProfile(Base):
    """Versioned financial snapshot tied to a user."""

    __tablename__ = "financial_profiles"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )

    # --- Income & expenses ---------------------------------------------------
    monthly_income: Mapped[Decimal] = mapped_column(
        Numeric(precision=12, scale=2),
        nullable=False,
    )
    fixed_expenses: Mapped[Decimal] = mapped_column(
        Numeric(precision=12, scale=2),
        nullable=False,
    )
    recurring_commitments_total: Mapped[Decimal] = mapped_column(
        Numeric(precision=12, scale=2),
        nullable=False,
        comment="Sum of active recurring-commitment monthly equivalents",
    )
    monthly_free_cash_flow: Mapped[Decimal] = mapped_column(
        Numeric(precision=12, scale=2),
        nullable=False,
        comment="income - fixed_expenses - recurring_commitments_total",
    )

    # --- Discretionary & emergency -------------------------------------------
    discretionary_spending_avg: Mapped[Decimal] = mapped_column(
        Numeric(precision=12, scale=2),
        nullable=False,
    )
    emergency_fund_balance: Mapped[Decimal] = mapped_column(
        Numeric(precision=12, scale=2),
        nullable=False,
    )
    emergency_buffer_months: Mapped[Decimal] = mapped_column(
        Numeric(precision=12, scale=4),
        nullable=False,
        comment="emergency_fund_balance / (fixed_expenses + recurring_commitments_total)",
    )

    # --- Savings metrics -----------------------------------------------------
    monthly_savings_target: Mapped[Decimal] = mapped_column(
        Numeric(precision=12, scale=2),
        nullable=False,
    )
    monthly_savings_actual: Mapped[Decimal] = mapped_column(
        Numeric(precision=12, scale=2),
        nullable=False,
    )
    monthly_savings_rate: Mapped[Decimal] = mapped_column(
        Numeric(precision=8, scale=4),
        nullable=False,
        comment="monthly_savings_actual / monthly_income",
    )

    # --- Variance / volatility -----------------------------------------------
    cashflow_variance: Mapped[Decimal | None] = mapped_column(
        Numeric(precision=12, scale=4),
        nullable=True,
        comment="Std-dev of recent free-cash-flow snapshots",
    )

    # --- Status & dates ------------------------------------------------------
    is_current: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
    )
    effective_date: Mapped[date] = mapped_column(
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
    user: Mapped["User"] = relationship(
        "User",
        back_populates="financial_profiles",
    )
    recommendations: Mapped[list["Recommendation"]] = relationship(
        "Recommendation",
        back_populates="financial_profile",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
