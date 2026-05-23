"""Pydantic schemas for User resource."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, field_validator


class UserCreate(BaseModel):
    """Schema for creating a new user."""

    email: str
    display_name: str
    currency: str = "INR"

    @field_validator("email")
    @classmethod
    def email_must_be_valid(cls, v: str) -> str:
        """Basic email format check."""
        if "@" not in v or "." not in v.split("@")[-1]:
            raise ValueError("Invalid email format")
        return v.lower().strip()

    @field_validator("display_name")
    @classmethod
    def display_name_not_empty(cls, v: str) -> str:
        """Ensure display name is not blank."""
        if not v or not v.strip():
            raise ValueError("Display name must not be empty")
        return v.strip()

    @field_validator("currency")
    @classmethod
    def currency_uppercase(cls, v: str) -> str:
        """Normalize currency code to uppercase."""
        return v.upper().strip()


class UserUpdate(BaseModel):
    """Schema for updating an existing user."""

    display_name: str | None = None
    currency: str | None = None

    @field_validator("display_name")
    @classmethod
    def display_name_not_empty(cls, v: str | None) -> str | None:
        """Ensure display name is not blank when provided."""
        if v is not None and not v.strip():
            raise ValueError("Display name must not be empty")
        return v.strip() if v is not None else v

    @field_validator("currency")
    @classmethod
    def currency_uppercase(cls, v: str | None) -> str | None:
        """Normalize currency code to uppercase when provided."""
        return v.upper().strip() if v is not None else v


class UserResponse(BaseModel):
    """Schema for user API responses."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: str
    display_name: str
    currency: str
    created_at: datetime
    updated_at: datetime
