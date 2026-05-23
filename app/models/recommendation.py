"""
Recommendation & RecommendationExplanation models.

A Recommendation captures the scoring engine's verdict for a purchase
item given the user's financial profile.  The companion Explanation
stores the human-readable rationale, per-factor breakdowns, warnings,
and actionable suggestions.
"""

import uuid
from datetime import datetime

from sqlalchemy import ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Recommendation(Base):
    """Scoring-engine verdict for a purchase item."""

    __tablename__ = "recommendations"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    purchase_item_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("purchase_items.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    financial_profile_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("financial_profiles.id", ondelete="CASCADE"),
        nullable=False,
    )

    score: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        comment="Overall score 0-100",
    )
    verdict: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        comment="'buy_now' | 'reasonable' | 'wait' | 'save_longer' | 'avoid'",
    )
    scoring_model_version: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    # --- JSONB payloads -------------------------------------------------------
    factor_scores: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False,
        comment="Per-factor score breakdown",
    )
    summary: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="Human-readable recommendation summary",
    )
    factor_explanations: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False,
        comment="Per-factor plain-language explanations",
    )
    warnings: Mapped[list] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        comment="Risk warnings surfaced by the engine",
    )
    suggestions: Mapped[list] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        comment="Actionable suggestions for the user",
    )
    raw_metrics: Mapped[dict] = mapped_column(
        JSONB,
        nullable=True,
        comment="Frozen raw analytics metrics at scoring time",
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
        back_populates="recommendations",
    )
    purchase_item: Mapped["PurchaseItem"] = relationship(
        "PurchaseItem",
        back_populates="recommendations",
    )
    financial_profile: Mapped["FinancialProfile"] = relationship(
        "FinancialProfile",
        back_populates="recommendations",
    )
    explanation: Mapped["RecommendationExplanation | None"] = relationship(
        "RecommendationExplanation",
        back_populates="recommendation",
        uselist=False,
        cascade="all, delete-orphan",
        lazy="selectin",
    )


class RecommendationExplanation(Base):
    """Human-readable explanation accompanying a Recommendation."""

    __tablename__ = "recommendation_explanations"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )
    recommendation_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("recommendations.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    summary: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    factor_explanations: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False,
        comment="Per-factor plain-language explanations",
    )
    warnings: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False,
        comment="Risk warnings surfaced by the engine",
    )
    suggestions: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False,
        comment="Actionable suggestions for the user",
    )
    created_at: Mapped[datetime] = mapped_column(
        nullable=False,
        server_default=func.now(),
    )

    # ------------------------------------------------------------------
    # Relationships
    # ------------------------------------------------------------------
    recommendation: Mapped["Recommendation"] = relationship(
        "Recommendation",
        back_populates="explanation",
    )
