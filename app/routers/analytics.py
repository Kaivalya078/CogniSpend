"""Analytics endpoints.

Provides pre-computed and on-demand analytical views over a user's
financial data — affordability ratios, spending summaries, and
price-trend analysis for individual purchase items.
"""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.dependencies import get_current_user, get_db, enforce_ownership
from app.models.user import User
from app.schemas.analytics import (
    AffordabilitySummaryResponse,
    PriceTrendResponse,
    SpendingSummaryResponse,
)
from app.services.analytics.db_queries import (
    compute_affordability_summary,
    compute_price_trend,
    compute_spending_summary,
)

router = APIRouter(
    prefix="/users/{user_id}/analytics",
    tags=["Analytics"],
)


@router.get(
    "/affordability-summary",
    response_model=AffordabilitySummaryResponse,
)
def affordability_summary(
    user_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AffordabilitySummaryResponse:
    """Return affordability ratios for all active purchase items.

    Each ratio expresses the item's price relative to the user's
    disposable income, total savings goals, and commitment burden.
    """
    enforce_ownership(path_user_id=user_id, current_user=current_user)
    result = compute_affordability_summary(db, user_id=user_id)
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No financial data found for user {user_id}",
        )
    return result


@router.get(
    "/spending-summary",
    response_model=SpendingSummaryResponse,
)
def spending_summary(
    user_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> SpendingSummaryResponse:
    """Return high-level spending metrics.

    Includes discretionary-income ratio, savings rate, and month-over-month
    trend indicators derived from the user's financial profile and
    commitment history.
    """
    enforce_ownership(path_user_id=user_id, current_user=current_user)
    result = compute_spending_summary(db, user_id=user_id)
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No financial data found for user {user_id}",
        )
    return result


@router.get(
    "/purchases/{purchase_id}/price-trend",
    response_model=PriceTrendResponse,
)
def price_trend(
    user_id: UUID,
    purchase_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PriceTrendResponse:
    """Return price-trend analysis for a specific purchase item.

    Aggregates price snapshots into a time series and computes
    directional indicators (rising / falling / stable).
    """
    enforce_ownership(path_user_id=user_id, current_user=current_user)
    result = compute_price_trend(
        db, user_id=user_id, purchase_id=purchase_id
    )
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No price data found for purchase {purchase_id}",
        )
    return result
