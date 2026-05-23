"""Pydantic schemas for PurchaseItem resource."""

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, field_validator

VALID_CATEGORIES = {
    "electronics",
    "furniture",
    "travel",
    "clothing",
    "health",
    "education",
    "other",
}
VALID_URGENCIES = {"low", "medium", "high", "critical"}


class PurchaseItemCreate(BaseModel):
    """Schema for creating a new purchase item to evaluate."""

    name: str
    category: str
    target_price: Decimal
    current_best_price: Decimal | None = None
    url: str | None = None
    user_priority: int
    urgency: str = "medium"

    @field_validator("name")
    @classmethod
    def name_not_empty(cls, v: str) -> str:
        """Ensure name is not blank."""
        if not v or not v.strip():
            raise ValueError("Name must not be empty")
        return v.strip()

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

    @field_validator("target_price")
    @classmethod
    def target_price_must_be_positive(cls, v: Decimal) -> Decimal:
        """Target price must be greater than zero."""
        if v <= 0:
            raise ValueError("Target price must be positive")
        return v

    @field_validator("current_best_price")
    @classmethod
    def best_price_must_be_positive(cls, v: Decimal | None) -> Decimal | None:
        """Current best price must be positive when provided."""
        if v is not None and v <= 0:
            raise ValueError("Current best price must be positive")
        return v

    @field_validator("user_priority")
    @classmethod
    def priority_in_range(cls, v: int) -> int:
        """Priority must be between 1 and 5 inclusive."""
        if v < 1 or v > 5:
            raise ValueError("User priority must be between 1 and 5")
        return v

    @field_validator("urgency")
    @classmethod
    def validate_urgency(cls, v: str) -> str:
        """Validate urgency against allowed values."""
        normalized = v.lower().strip()
        if normalized not in VALID_URGENCIES:
            raise ValueError(
                f"Urgency must be one of: {', '.join(sorted(VALID_URGENCIES))}"
            )
        return normalized


class PurchaseItemUpdate(BaseModel):
    """Schema for updating an existing purchase item."""

    name: str | None = None
    category: str | None = None
    target_price: Decimal | None = None
    current_best_price: Decimal | None = None
    url: str | None = None
    user_priority: int | None = None
    urgency: str | None = None
    is_active: bool | None = None

    @field_validator("name")
    @classmethod
    def name_not_empty(cls, v: str | None) -> str | None:
        """Ensure name is not blank when provided."""
        if v is not None and not v.strip():
            raise ValueError("Name must not be empty")
        return v.strip() if v is not None else v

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

    @field_validator("target_price")
    @classmethod
    def target_price_must_be_positive(cls, v: Decimal | None) -> Decimal | None:
        """Target price must be positive when provided."""
        if v is not None and v <= 0:
            raise ValueError("Target price must be positive")
        return v

    @field_validator("current_best_price")
    @classmethod
    def best_price_must_be_positive(cls, v: Decimal | None) -> Decimal | None:
        """Current best price must be positive when provided."""
        if v is not None and v <= 0:
            raise ValueError("Current best price must be positive")
        return v

    @field_validator("user_priority")
    @classmethod
    def priority_in_range(cls, v: int | None) -> int | None:
        """Priority must be between 1 and 5 when provided."""
        if v is not None and (v < 1 or v > 5):
            raise ValueError("User priority must be between 1 and 5")
        return v

    @field_validator("urgency")
    @classmethod
    def validate_urgency(cls, v: str | None) -> str | None:
        """Validate urgency against allowed values when provided."""
        if v is None:
            return v
        normalized = v.lower().strip()
        if normalized not in VALID_URGENCIES:
            raise ValueError(
                f"Urgency must be one of: {', '.join(sorted(VALID_URGENCIES))}"
            )
        return normalized


class PurchaseItemResponse(BaseModel):
    """Schema for purchase item API responses."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    name: str
    category: str
    target_price: Decimal
    current_best_price: Decimal | None
    url: str | None
    user_priority: int
    urgency: str
    is_active: bool
    created_at: datetime
    updated_at: datetime
