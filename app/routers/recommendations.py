"""Purchase-recommendation endpoints.

Generates, lists, and retrieves AI-driven purchase recommendations
produced by the scoring/orchestration pipeline.
"""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.dependencies import enforce_ownership, get_current_user, get_db
from app.models.recommendation import Recommendation
from app.models.purchase_item import PurchaseItem
from app.models.user import User
from app.schemas.recommendation import RecommendationResponse
from app.services.recommendation.orchestrator import generate_recommendation

router = APIRouter(tags=["Recommendations"])


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _get_recommendation_or_404(
    db: Session, recommendation_id: UUID
) -> Recommendation:
    """Fetch a recommendation by primary key or raise 404."""
    rec = db.get(Recommendation, recommendation_id)
    if rec is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Recommendation {recommendation_id} not found",
        )
    return rec


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.post(
    "/users/{user_id}/purchases/{purchase_id}/recommend",
    response_model=RecommendationResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_recommendation(
    user_id: UUID,
    purchase_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Recommendation:
    """Generate a new purchase recommendation via the scoring orchestrator.

    The orchestrator gathers the user's financial profile, commitments,
    goals, and price history, then runs the scoring pipeline to produce
    a holistic buy/wait/skip recommendation.
    """
    enforce_ownership(path_user_id=user_id, current_user=current_user)
    try:
        generate_recommendation(
            db, user_id=user_id, purchase_item_id=purchase_id
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        )
    # Return the most recently persisted recommendation for this purchase
    rec = db.execute(
        select(Recommendation)
        .where(
            Recommendation.user_id == user_id,
            Recommendation.purchase_item_id == purchase_id,
        )
        .order_by(Recommendation.created_at.desc())
        .limit(1)
    ).scalar_one()
    return rec


@router.get(
    "/users/{user_id}/purchases/{purchase_id}/recommendations",
    response_model=list[RecommendationResponse],
)
def list_item_recommendations(
    user_id: UUID,
    purchase_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[Recommendation]:
    """List the recommendation history for a specific purchase item."""
    enforce_ownership(path_user_id=user_id, current_user=current_user)
    stmt = (
        select(Recommendation)
        .where(
            Recommendation.user_id == user_id,
            Recommendation.purchase_item_id == purchase_id,
        )
        .order_by(Recommendation.created_at.desc())
    )
    return list(db.execute(stmt).scalars().all())


@router.get(
    "/users/{user_id}/recommendations/latest",
    response_model=list[RecommendationResponse],
)
def latest_recommendations(
    user_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[Recommendation]:
    """Return the most recent recommendation for each active purchase item.

    Uses a correlated subquery to select only the latest recommendation
    per purchase item where the item is still active.
    """
    enforce_ownership(path_user_id=user_id, current_user=current_user)
    # Subquery: latest recommendation id per purchase item
    latest_subq = (
        select(
            Recommendation.purchase_item_id,
            Recommendation.created_at,
        )
        .where(Recommendation.user_id == user_id)
        .distinct(Recommendation.purchase_item_id)
        .order_by(
            Recommendation.purchase_item_id,
            Recommendation.created_at.desc(),
        )
        .subquery()
    )

    stmt = (
        select(Recommendation)
        .join(
            latest_subq,
            (Recommendation.purchase_item_id == latest_subq.c.purchase_item_id)
            & (Recommendation.created_at == latest_subq.c.created_at),
        )
        .join(PurchaseItem, Recommendation.purchase_item_id == PurchaseItem.id)
        .where(
            Recommendation.user_id == user_id,
            PurchaseItem.is_active == True,  # noqa: E712
        )
        .order_by(Recommendation.created_at.desc())
    )
    return list(db.execute(stmt).scalars().all())


@router.get(
    "/recommendations/{recommendation_id}",
    response_model=RecommendationResponse,
)
def get_recommendation(
    recommendation_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Recommendation:
    """Retrieve the full detail of a single recommendation.

    The recommendation's ``user_id`` is verified against the authenticated
    user to enforce ownership.
    """
    rec = _get_recommendation_or_404(db, recommendation_id)
    enforce_ownership(path_user_id=rec.user_id, current_user=current_user)
    return rec
