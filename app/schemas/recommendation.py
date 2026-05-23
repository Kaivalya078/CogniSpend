"""Pydantic schemas for Recommendation and scoring sandbox resources."""

import math
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, field_validator, model_validator

VALID_URGENCIES = {"low", "medium", "high", "critical"}
VALID_PRICE_TRENDS = {
    "falling_steeply",
    "falling",
    "stable",
    "rising",
    "rising_steeply",
}


class RecommendationResponse(BaseModel):
    """Schema for full recommendation API responses.

    Contains the complete scoring breakdown, factor explanations,
    warnings, and actionable suggestions.
    """

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    purchase_item_id: UUID
    financial_profile_id: UUID
    score: int
    verdict: str
    scoring_model_version: str
    factor_scores: dict[str, float]
    summary: str
    factor_explanations: dict[str, str]
    warnings: list[str]
    suggestions: list[str]
    created_at: datetime


class RecommendationSummary(BaseModel):
    """Lightweight recommendation summary for list views.

    Includes denormalized purchase_name for convenience so the client
    doesn't need a separate lookup.
    """

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    purchase_item_id: UUID
    purchase_name: str
    score: int
    verdict: str
    created_at: datetime


class ScoringFactorWeights(BaseModel):
    """Custom weights for the scoring engine.

    All seven weights must sum to exactly 1.0 (within floating-point
    tolerance).
    """

    affordability: float = 0.30
    savings_health: float = 0.15
    emergency_buffer: float = 0.15
    price_trend: float = 0.10
    priority: float = 0.10
    discretionary: float = 0.10
    timing: float = 0.10

    @model_validator(mode="after")
    def weights_must_sum_to_one(self) -> "ScoringFactorWeights":
        """Ensure all factor weights sum to 1.0."""
        total = (
            self.affordability
            + self.savings_health
            + self.emergency_buffer
            + self.price_trend
            + self.priority
            + self.discretionary
            + self.timing
        )
        if not math.isclose(total, 1.0, abs_tol=1e-6):
            raise ValueError(
                f"Scoring weights must sum to 1.0, got {total:.6f}"
            )
        return self


class SandboxRequest(BaseModel):
    """Schema for the scoring sandbox endpoint.

    Allows users to simulate a purchase recommendation without
    persisting any data. All financial profile fields and item
    details are provided inline.
    """

    monthly_income: Decimal
    fixed_expenses: Decimal
    recurring_commitments_total: Decimal
    emergency_fund_balance: Decimal
    monthly_savings_target: Decimal
    monthly_savings_actual: Decimal
    discretionary_spending_avg: Decimal
    item_price: Decimal
    user_priority: int
    urgency: str
    price_trend_direction: str = "stable"
    has_competing_goals: bool = False
    weights: ScoringFactorWeights | None = None

    @field_validator(
        "monthly_income",
        "fixed_expenses",
        "recurring_commitments_total",
        "emergency_fund_balance",
        "monthly_savings_target",
        "monthly_savings_actual",
        "discretionary_spending_avg",
    )
    @classmethod
    def monetary_fields_non_negative(cls, v: Decimal, info: object) -> Decimal:
        """All monetary fields must be zero or positive."""
        if v < 0:
            raise ValueError(f"{info.field_name} must be non-negative")
        return v

    @field_validator("item_price")
    @classmethod
    def item_price_must_be_positive(cls, v: Decimal) -> Decimal:
        """Item price must be greater than zero."""
        if v <= 0:
            raise ValueError("Item price must be positive")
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

    @field_validator("price_trend_direction")
    @classmethod
    def validate_price_trend(cls, v: str) -> str:
        """Validate price trend direction against allowed values."""
        normalized = v.lower().strip()
        if normalized not in VALID_PRICE_TRENDS:
            raise ValueError(
                f"Price trend must be one of: {', '.join(sorted(VALID_PRICE_TRENDS))}"
            )
        return normalized


class SandboxResponse(BaseModel):
    """Schema for scoring sandbox results.

    Returns the same scoring breakdown as a persisted recommendation
    but without ids or timestamps.
    """

    score: int
    verdict: str
    factor_scores: dict[str, float]
    factor_explanations: dict[str, str]
    warnings: list[str]
    suggestions: list[str]
    weights_used: dict[str, float]
