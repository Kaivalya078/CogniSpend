"""Decision flow endpoint — single-call purchase evaluation.

Provides a streamlined endpoint that creates a purchase item,
generates a recommendation, and returns everything in one response.
"""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.dependencies import enforce_ownership, get_current_user, get_db
from app.models.user import User
from app.schemas.decision import DecisionRequest, DecisionResponse
from app.services.decision import evaluate_purchase

router = APIRouter(
    prefix="/users/{user_id}/decide",
    tags=["Decision Flow"],
)


@router.post(
    "/",
    response_model=DecisionResponse,
    status_code=status.HTTP_201_CREATED,
)
def decide_purchase(
    user_id: UUID,
    payload: DecisionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    """Evaluate a purchase in a single call.

    Creates a purchase item, records an initial price snapshot,
    generates a buy/wait/skip recommendation via the scoring
    pipeline, and returns the combined result along with any
    alerts triggered during the evaluation.

    The user **must** have a current financial profile for the
    recommendation engine to run.
    """
    enforce_ownership(path_user_id=user_id, current_user=current_user)
    try:
        result = evaluate_purchase(db, user_id=user_id, request=payload)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        )
    return result
