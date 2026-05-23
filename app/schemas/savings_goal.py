"""Pydantic schemas for SavingsGoal resource."""

from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, field_validator


class SavingsGoalCreate(BaseModel):
    """Schema for creating a new savings goal."""

    name: str
    target_amount: Decimal
    current_amount: Decimal = Decimal("0")
    target_date: date | None = None
    priority: int

    @field_validator("name")
    @classmethod
    def name_not_empty(cls, v: str) -> str:
        """Ensure name is not blank."""
        if not v or not v.strip():
            raise ValueError("Name must not be empty")
        return v.strip()

    @field_validator("target_amount")
    @classmethod
    def target_amount_must_be_positive(cls, v: Decimal) -> Decimal:
        """Target amount must be greater than zero."""
        if v <= 0:
            raise ValueError("Target amount must be positive")
        return v

    @field_validator("current_amount")
    @classmethod
    def current_amount_non_negative(cls, v: Decimal) -> Decimal:
        """Current amount must not be negative."""
        if v < 0:
            raise ValueError("Current amount must be non-negative")
        return v

    @field_validator("priority")
    @classmethod
    def priority_at_least_one(cls, v: int) -> int:
        """Priority must be 1 or higher."""
        if v < 1:
            raise ValueError("Priority must be >= 1")
        return v


class SavingsGoalUpdate(BaseModel):
    """Schema for updating an existing savings goal."""

    name: str | None = None
    target_amount: Decimal | None = None
    current_amount: Decimal | None = None
    target_date: date | None = None
    priority: int | None = None
    is_active: bool | None = None

    @field_validator("name")
    @classmethod
    def name_not_empty(cls, v: str | None) -> str | None:
        """Ensure name is not blank when provided."""
        if v is not None and not v.strip():
            raise ValueError("Name must not be empty")
        return v.strip() if v is not None else v

    @field_validator("target_amount")
    @classmethod
    def target_amount_must_be_positive(cls, v: Decimal | None) -> Decimal | None:
        """Target amount must be greater than zero when provided."""
        if v is not None and v <= 0:
            raise ValueError("Target amount must be positive")
        return v

    @field_validator("current_amount")
    @classmethod
    def current_amount_non_negative(cls, v: Decimal | None) -> Decimal | None:
        """Current amount must not be negative when provided."""
        if v is not None and v < 0:
            raise ValueError("Current amount must be non-negative")
        return v

    @field_validator("priority")
    @classmethod
    def priority_at_least_one(cls, v: int | None) -> int | None:
        """Priority must be 1 or higher when provided."""
        if v is not None and v < 1:
            raise ValueError("Priority must be >= 1")
        return v


class SavingsGoalResponse(BaseModel):
    """Schema for savings goal API responses."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    name: str
    target_amount: Decimal
    current_amount: Decimal
    target_date: date | None
    priority: int
    is_active: bool
    created_at: datetime
    updated_at: datetime
