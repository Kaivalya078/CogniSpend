"""DB-backed analytics query functions.

These functions are the bridge between the analytics router and the
pure-computation analytics services.  They load necessary ORM objects
from the database, delegate computation to the factor modules, and
return the Pydantic response schemas the router expects.
"""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.financial_profile import FinancialProfile
from app.models.price_snapshot import PriceSnapshot
from app.models.purchase_item import PurchaseItem
from app.models.recurring_commitment import RecurringCommitment
from app.schemas.analytics import (
    AffordabilityItemResponse,
    AffordabilitySummaryResponse,
    PriceTrendResponse,
    SpendingSummaryResponse,
)
from app.services.analytics.affordability import compute_affordability
from app.services.analytics.cashflow_volatility import compute_timing_score
from app.services.analytics.spending_patterns import compute_savings_health
from app.services.pricing.trend_analysis import compute_price_trend as _compute_raw_price_trend


def _get_current_profile(db: Session, user_id: UUID) -> FinancialProfile | None:
    """Fetch the current active financial profile for a user."""
    return db.scalars(
        select(FinancialProfile)
        .where(FinancialProfile.user_id == user_id)
        .where(FinancialProfile.is_current.is_(True))
        .order_by(FinancialProfile.created_at.desc())
        .limit(1)
    ).first()


def compute_affordability_summary(
    db: Session,
    user_id: UUID,
) -> AffordabilitySummaryResponse | None:
    """Compute affordability ratios for all active purchase items.

    Args:
        db: SQLAlchemy database session.
        user_id: The user whose affordability to compute.

    Returns:
        AffordabilitySummaryResponse, or None if the user has no financial profile.
    """
    profile = _get_current_profile(db, user_id)
    if profile is None:
        return None

    purchase_items = list(
        db.scalars(
            select(PurchaseItem)
            .where(PurchaseItem.user_id == user_id)
            .where(PurchaseItem.is_active.is_(True))
        ).all()
    )

    items_response: list[AffordabilityItemResponse] = []
    for item in purchase_items:
        item_price = item.current_best_price or item.target_price
        result = compute_affordability(
            item_price=item_price,
            monthly_free_cash_flow=profile.monthly_free_cash_flow,
        )
        ratio = result.raw_metrics.get("affordability_ratio", 0.0)
        months_eq = result.raw_metrics.get("months_of_fcf", 0.0)

        if ratio <= 0.25:
            status_label = "very_affordable"
        elif ratio <= 1.0:
            status_label = "affordable"
        elif ratio <= 2.0:
            status_label = "stretch"
        else:
            status_label = "not_affordable"

        items_response.append(
            AffordabilityItemResponse(
                purchase_id=item.id,
                purchase_name=item.name,
                current_price=float(item_price),
                target_price=float(item.target_price),
                affordability_ratio=float(ratio),
                monthly_free_cash_flow=float(profile.monthly_free_cash_flow),
                month_equivalent=float(months_eq),
                status=status_label,
            )
        )

    return AffordabilitySummaryResponse(
        user_id=user_id,
        items=items_response,
        total_items=len(items_response),
    )


def compute_spending_summary(
    db: Session,
    user_id: UUID,
) -> SpendingSummaryResponse | None:
    """Compute high-level spending metrics for a user.

    Args:
        db: SQLAlchemy database session.
        user_id: The user whose spending to summarise.

    Returns:
        SpendingSummaryResponse, or None if no financial profile exists.
    """
    profile = _get_current_profile(db, user_id)
    if profile is None:
        return None

    # Compute cashflow variance label
    variance = float(profile.cashflow_variance) if profile.cashflow_variance is not None else 0.0

    if profile.monthly_free_cash_flow >= 0:
        summary_label = "positive_cashflow"
    else:
        summary_label = "negative_cashflow"

    return SpendingSummaryResponse(
        user_id=user_id,
        monthly_income=float(profile.monthly_income),
        fixed_expenses=float(profile.fixed_expenses),
        recurring_commitments_total=float(profile.recurring_commitments_total),
        monthly_free_cash_flow=float(profile.monthly_free_cash_flow),
        discretionary_spending_avg=float(profile.discretionary_spending_avg),
        monthly_savings_rate=float(profile.monthly_savings_rate),
        emergency_buffer_months=float(profile.emergency_buffer_months),
        cashflow_variance=variance,
        summary_label=summary_label,
    )


def compute_price_trend(
    db: Session,
    user_id: UUID,
    purchase_id: UUID,
) -> PriceTrendResponse | None:
    """Compute price trend analysis for a specific purchase item.

    Args:
        db: SQLAlchemy database session.
        user_id: The owning user (used for ownership check).
        purchase_id: The purchase item to analyse.

    Returns:
        PriceTrendResponse, or None if item not found or no snapshots.
    """
    item = db.scalars(
        select(PurchaseItem).where(
            PurchaseItem.id == purchase_id,
            PurchaseItem.user_id == user_id,
        )
    ).first()
    if item is None:
        return None

    snapshots = list(
        db.scalars(
            select(PriceSnapshot)
            .where(PriceSnapshot.purchase_item_id == purchase_id)
            .order_by(PriceSnapshot.observed_date.asc())
        ).all()
    )

    result = _compute_raw_price_trend(snapshots)
    current_price = float(item.current_best_price or item.target_price)

    avg_30d: float | None = None
    avg_90d: float | None = None

    if snapshots:
        from datetime import date, timedelta
        today = date.today()
        cutoff_30 = today - timedelta(days=30)
        cutoff_90 = today - timedelta(days=90)
        prices_30 = [float(s.price) for s in snapshots if s.observed_date >= cutoff_30]
        prices_90 = [float(s.price) for s in snapshots if s.observed_date >= cutoff_90]
        avg_30d = sum(prices_30) / len(prices_30) if prices_30 else None
        avg_90d = sum(prices_90) / len(prices_90) if prices_90 else None

    low = float(result.price_range[0]) if result.snapshot_count > 0 else None
    high = float(result.price_range[1]) if result.snapshot_count > 0 else None

    return PriceTrendResponse(
        user_id=user_id,
        purchase_id=purchase_id,
        purchase_name=item.name,
        current_price=current_price,
        avg_30d_price=avg_30d,
        avg_90d_price=avg_90d,
        trend_direction=result.trend_direction,
        trend_strength=float(abs(result.trend_magnitude_pct)),
        snapshot_count=result.snapshot_count,
        price_range_low=low,
        price_range_high=high,
    )
