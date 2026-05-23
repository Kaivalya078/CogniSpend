"""Pydantic schemas for PriceSnapshot resource."""

from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, field_validator

VALID_SOURCES = {"manual", "url", "api"}


class PriceSnapshotCreate(BaseModel):
    """Schema for creating a new price snapshot for a purchase item."""

    price: Decimal
    source: str = "manual"
    notes: str | None = None
    observed_date: date | None = None

    @field_validator("price")
    @classmethod
    def price_must_be_positive(cls, v: Decimal) -> Decimal:
        """Price must be greater than zero."""
        if v <= 0:
            raise ValueError("Price must be positive")
        return v

    @field_validator("source")
    @classmethod
    def validate_source(cls, v: str) -> str:
        """Validate source against allowed values."""
        normalized = v.lower().strip()
        if normalized not in VALID_SOURCES:
            raise ValueError(
                f"Source must be one of: {', '.join(sorted(VALID_SOURCES))}"
            )
        return normalized


class PriceSnapshotResponse(BaseModel):
    """Schema for price snapshot API responses."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    purchase_item_id: UUID
    price: Decimal
    source: str
    notes: str | None
    observed_date: date
    created_at: datetime
