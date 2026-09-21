"""
Alert model — tracks notifications for price drops, verdict changes,
budget warnings, and other user-relevant events.
"""

import uuid
from datetime import datetime

from sqlalchemy import Boolean, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Alert(Base):
    """User-facing notification triggered by system events."""

    __tablename__ = "alerts"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    alert_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        comment="'price_drop' | 'verdict_change' | 'budget_warning' | 'goal_milestone' | 'general'",
    )
    severity: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="info",
        comment="'info' | 'warning' | 'critical'",
    )
    title: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    message: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    is_read: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
    )
    # Optional reference to the related purchase item
    purchase_item_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("purchase_items.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    # Optional reference to the related recommendation
    recommendation_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("recommendations.id", ondelete="SET NULL"),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        nullable=False,
        server_default=func.now(),
    )

    # ------------------------------------------------------------------
    # Relationships
    # ------------------------------------------------------------------
    user: Mapped["User"] = relationship(
        "User",
        back_populates="alerts",
    )
    purchase_item: Mapped["PurchaseItem | None"] = relationship(
        "PurchaseItem",
        lazy="selectin",
    )
    recommendation: Mapped["Recommendation | None"] = relationship(
        "Recommendation",
        lazy="selectin",
    )
