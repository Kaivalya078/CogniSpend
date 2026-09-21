"""Pydantic v2 schemas for authentication endpoints."""

from pydantic import BaseModel, ConfigDict, field_validator


class RegisterRequest(BaseModel):
    """Schema for user registration."""

    email: str
    password: str
    display_name: str
    currency: str = "INR"

    @field_validator("email")
    @classmethod
    def email_must_be_valid(cls, v: str) -> str:
        """Basic email format check."""
        if "@" not in v or "." not in v.split("@")[-1]:
            raise ValueError("Invalid email format")
        return v.lower().strip()

    @field_validator("password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        """Enforce a minimum password length."""
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters")
        return v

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


class LoginRequest(BaseModel):
    """Schema for user login."""

    email: str
    password: str

    @field_validator("email")
    @classmethod
    def email_normalize(cls, v: str) -> str:
        return v.lower().strip()


class TokenResponse(BaseModel):
    """JWT token pair returned on successful auth."""

    model_config = ConfigDict(from_attributes=True)

    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class TokenRefreshRequest(BaseModel):
    """Schema for refreshing an access token."""

    refresh_token: str


class SetPasswordRequest(BaseModel):
    """Schema for legacy users setting their password for the first time."""

    email: str
    password: str

    @field_validator("email")
    @classmethod
    def email_normalize(cls, v: str) -> str:
        return v.lower().strip()

    @field_validator("password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters")
        return v
