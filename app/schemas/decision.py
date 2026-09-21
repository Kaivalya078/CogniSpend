"""Pydantic schemas for the single-call Decision Flow endpoint.

DecisionRequest bundles everything needed to evaluate a purchase in one call.
DecisionResponse combines the created purchase item, the generated
recommendation, and any alerts triggered during the flow.
"""

from decimal import Decimal

from pydantic import BaseModel, field_validator

from app.schemas.alert import AlertResponse
from app.schemas.purchase_item import (
    VALID_CATEGORIES,
    VALID_URGENCIES,
    PurchaseItemResponse,
)
from app.schemas.recommendation import RecommendationResponse


class DecisionRequest(BaseModel):
    """Everything needed to evaluate a purchase in a single call.

    The caller provides item details and priority/urgency signals.
    The system creates the purchase item, records an initial price
    snapshot, generates a recommendation, and returns the combined
    result.
    """

    name: str
    category: str
    price: Decimal
    url: str | None = None
    user_priority: int = 3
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
        """Validate category against allowed purchase-item values."""
        normalized = v.lower().strip()
        if normalized not in VALID_CATEGORIES:
            raise ValueError(
                f"Category must be one of: {', '.join(sorted(VALID_CATEGORIES))}"
            )
        return normalized

    @field_validator("price")
    @classmethod
    def price_must_be_positive(cls, v: Decimal) -> Decimal:
        """Price must be greater than zero."""
        if v <= 0:
            raise ValueError("Price must be positive")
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


class DecisionResponse(BaseModel):
    """Combined result from the single-call decision flow.

    Bundles the newly created purchase item, the generated
    recommendation, and any alerts that were triggered during
    the evaluation (e.g. budget warnings, verdict alerts).
    """

    purchase_item: PurchaseItemResponse
    recommendation: RecommendationResponse
    alerts: list[AlertResponse]
