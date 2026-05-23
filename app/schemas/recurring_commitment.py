"""Pydantic schemas for RecurringCommitment resource."""

from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, field_validator

VALID_FREQUENCIES = {"monthly", "quarterly", "annual"}
VALID_CATEGORIES = {"rent", "subscription", "loan", "insurance", "other"}


class RecurringCommitmentCreate(BaseModel):
    """Schema for creating a new recurring commitment."""

    name: str
    amount: Decimal
    frequency: str
    category: str
    start_date: date
    end_date: date | None = None

    @field_validator("name")
    @classmethod
    def name_not_empty(cls, v: str) -> str:
        """Ensure name is not blank."""
        if not v or not v.strip():
            raise ValueError("Name must not be empty")
        return v.strip()

    @field_validator("amount")
    @classmethod
    def amount_must_be_positive(cls, v: Decimal) -> Decimal:
        """Amount must be greater than zero."""
        if v <= 0:
            raise ValueError("Amount must be positive")
        return v

    @field_validator("frequency")
    @classmethod
    def validate_frequency(cls, v: str) -> str:
        """Validate frequency against allowed values."""
        normalized = v.lower().strip()
        if normalized not in VALID_FREQUENCIES:
            raise ValueError(
                f"Frequency must be one of: {', '.join(sorted(VALID_FREQUENCIES))}"
            )
        return normalized

    @field_validator("category")
    @classmethod
    def validate_category(cls, v: str) -> str:
        """Validate category against allowed values."""
        normalized = v.lower().strip()
        if normalized not in VALID_CATEGORIES:
            raise ValueError(
                f"Category must be one of: {', '.join(sorted(VALID_CATEGORIES))}"
            )
        return normalized


class RecurringCommitmentUpdate(BaseModel):
    """Schema for updating an existing recurring commitment."""

    name: str | None = None
    amount: Decimal | None = None
    frequency: str | None = None
    category: str | None = None
    is_active: bool | None = None
    end_date: date | None = None

    @field_validator("name")
    @classmethod
    def name_not_empty(cls, v: str | None) -> str | None:
        """Ensure name is not blank when provided."""
        if v is not None and not v.strip():
            raise ValueError("Name must not be empty")
        return v.strip() if v is not None else v

    @field_validator("amount")
    @classmethod
    def amount_must_be_positive(cls, v: Decimal | None) -> Decimal | None:
        """Amount must be greater than zero when provided."""
        if v is not None and v <= 0:
            raise ValueError("Amount must be positive")
        return v

    @field_validator("frequency")
    @classmethod
    def validate_frequency(cls, v: str | None) -> str | None:
        """Validate frequency against allowed values when provided."""
        if v is None:
            return v
        normalized = v.lower().strip()
        if normalized not in VALID_FREQUENCIES:
            raise ValueError(
                f"Frequency must be one of: {', '.join(sorted(VALID_FREQUENCIES))}"
            )
        return normalized

    @field_validator("category")
    @classmethod
    def validate_category(cls, v: str | None) -> str | None:
        """Validate category against allowed values when provided."""
        if v is None:
            return v
        normalized = v.lower().strip()
        if normalized not in VALID_CATEGORIES:
            raise ValueError(
                f"Category must be one of: {', '.join(sorted(VALID_CATEGORIES))}"
            )
        return normalized


class RecurringCommitmentResponse(BaseModel):
    """Schema for recurring commitment API responses.

    Includes the computed monthly_equivalent field derived from
    amount and frequency.
    """

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    name: str
    amount: Decimal
    frequency: str
    monthly_equivalent: Decimal
    category: str
    is_active: bool
    start_date: date
    end_date: date | None
    created_at: datetime
    updated_at: datetime
