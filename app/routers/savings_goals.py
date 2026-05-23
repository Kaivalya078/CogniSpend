"""Savings-goal management endpoints.

Provides CRUD operations for user savings goals with soft-delete support.
"""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.dependencies import get_db
from app.models.savings_goal import SavingsGoal
from app.schemas.savings_goal import (
    SavingsGoalCreate,
    SavingsGoalResponse,
    SavingsGoalUpdate,
)

router = APIRouter(
    prefix="/users/{user_id}/goals",
    tags=["Savings Goals"],
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _get_goal_or_404(db: Session, user_id: UUID, goal_id: UUID) -> SavingsGoal:
    """Fetch a savings goal scoped to the given user, or raise 404."""
    stmt = select(SavingsGoal).where(
        SavingsGoal.id == goal_id,
        SavingsGoal.user_id == user_id,
    )
    goal = db.execute(stmt).scalar_one_or_none()
    if goal is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Savings goal {goal_id} not found for user {user_id}",
        )
    return goal


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.post(
    "/",
    response_model=SavingsGoalResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_goal(
    user_id: UUID,
    payload: SavingsGoalCreate,
    db: Session = Depends(get_db),
) -> SavingsGoal:
    """Create a new savings goal for the user."""
    goal = SavingsGoal(**payload.model_dump(), user_id=user_id)
    db.add(goal)
    db.commit()
    db.refresh(goal)
    return goal


@router.get("/", response_model=list[SavingsGoalResponse])
def list_active_goals(
    user_id: UUID,
    db: Session = Depends(get_db),
) -> list[SavingsGoal]:
    """List all active savings goals for a user."""
    stmt = (
        select(SavingsGoal)
        .where(
            SavingsGoal.user_id == user_id,
            SavingsGoal.is_active == True,  # noqa: E712
        )
        .order_by(SavingsGoal.created_at.desc())
    )
    return list(db.execute(stmt).scalars().all())


@router.patch("/{goal_id}", response_model=SavingsGoalResponse)
def update_goal(
    user_id: UUID,
    goal_id: UUID,
    payload: SavingsGoalUpdate,
    db: Session = Depends(get_db),
) -> SavingsGoal:
    """Partially update a savings goal."""
    goal = _get_goal_or_404(db, user_id, goal_id)
    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(goal, field, value)
    db.commit()
    db.refresh(goal)
    return goal


@router.delete("/{goal_id}", response_model=SavingsGoalResponse)
def delete_goal(
    user_id: UUID,
    goal_id: UUID,
    db: Session = Depends(get_db),
) -> SavingsGoal:
    """Soft-delete a savings goal by setting is_active to False."""
    goal = _get_goal_or_404(db, user_id, goal_id)
    goal.is_active = False
    db.commit()
    db.refresh(goal)
    return goal
