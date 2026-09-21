"""Pydantic schemas for Alert resource."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, field_validator

VALID_ALERT_TYPES = {"price_drop", "verdict_change", "budget_warning", "goal_milestone", "general"}
VALID_SEVERITIES = {"info", "warning", "critical"}


class AlertCreate(BaseModel):
    """Schema for creating a new alert (internal use by services)."""

    alert_type: str
    severity: str = "info"
    title: str
    message: str
    purchase_item_id: UUID | None = None
    recommendation_id: UUID | None = None

    @field_validator("alert_type")
    @classmethod
    def validate_alert_type(cls, v: str) -> str:
        normalized = v.lower().strip()
        if normalized not in VALID_ALERT_TYPES:
            raise ValueError(
                f"Alert type must be one of: {', '.join(sorted(VALID_ALERT_TYPES))}"
            )
        return normalized

    @field_validator("severity")
    @classmethod
    def validate_severity(cls, v: str) -> str:
        normalized = v.lower().strip()
        if normalized not in VALID_SEVERITIES:
            raise ValueError(
                f"Severity must be one of: {', '.join(sorted(VALID_SEVERITIES))}"
            )
        return normalized

    @field_validator("title")
    @classmethod
    def title_not_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Title must not be empty")
        return v.strip()


class AlertUpdate(BaseModel):
    """Schema for updating an alert (mark as read)."""

    is_read: bool | None = None


class AlertResponse(BaseModel):
    """Schema for alert API responses."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    alert_type: str
    severity: str
    title: str
    message: str
    is_read: bool
    purchase_item_id: UUID | None
    recommendation_id: UUID | None
    created_at: datetime
