"""Pydantic schemas for FinancialProfile resource."""

from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, field_validator


class FinancialProfileCreate(BaseModel):
    """Schema for creating a new financial profile snapshot."""

    monthly_income: Decimal
    fixed_expenses: Decimal
    emergency_fund_balance: Decimal
    monthly_savings_target: Decimal
    monthly_savings_actual: Decimal
    discretionary_spending_avg: Decimal
    effective_date: date | None = None

    @field_validator(
        "monthly_income",
        "fixed_expenses",
        "emergency_fund_balance",
        "monthly_savings_target",
        "monthly_savings_actual",
        "discretionary_spending_avg",
    )
    @classmethod
    def must_be_non_negative(cls, v: Decimal, info: object) -> Decimal:
        """All monetary fields must be zero or positive."""
        if v < 0:
            raise ValueError(f"{info.field_name} must be non-negative")
        return v


class FinancialProfileResponse(BaseModel):
    """Schema for financial profile API responses.

    Includes several computed/derived fields:
    - monthly_free_cash_flow: income minus fixed expenses minus recurring commitments
    - emergency_buffer_months: how many months the emergency fund covers
    - monthly_savings_rate: actual savings as a percentage of income
    """

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    monthly_income: Decimal
    fixed_expenses: Decimal
    recurring_commitments_total: Decimal
    monthly_free_cash_flow: Decimal
    discretionary_spending_avg: Decimal
    emergency_fund_balance: Decimal
    emergency_buffer_months: Decimal
    monthly_savings_target: Decimal
    monthly_savings_actual: Decimal
    monthly_savings_rate: Decimal
    cashflow_variance: Decimal | None
    is_current: bool
    effective_date: date
    created_at: datetime
