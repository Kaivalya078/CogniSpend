"""Savings-goal management endpoints.

Provides CRUD operations for user savings goals with soft-delete support.
"""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.dependencies import get_current_user, get_db, enforce_ownership
from app.models.savings_goal import SavingsGoal
from app.models.user import User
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
    current_user: User = Depends(get_current_user),
) -> SavingsGoal:
    """Create a new savings goal for the user."""
    enforce_ownership(path_user_id=user_id, current_user=current_user)
    goal = SavingsGoal(**payload.model_dump(), user_id=user_id)
    db.add(goal)
    db.commit()
    db.refresh(goal)
    return goal


@router.get("/", response_model=list[SavingsGoalResponse])
def list_active_goals(
    user_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[SavingsGoal]:
    """List all active savings goals for a user."""
    enforce_ownership(path_user_id=user_id, current_user=current_user)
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
    current_user: User = Depends(get_current_user),
) -> SavingsGoal:
    """Partially update a savings goal.

    When ``current_amount`` changes, the endpoint checks whether the
    progress crossed a milestone (25 / 50 / 75 / 100 %) and, if so,
    fires a goal-milestone alert.
    """
    enforce_ownership(path_user_id=user_id, current_user=current_user)
    goal = _get_goal_or_404(db, user_id, goal_id)

    # Snapshot completion percentage before the update
    old_pct = (
        int(goal.current_amount / goal.target_amount * 100)
        if goal.target_amount > 0
        else 0
    )

    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(goal, field, value)
    db.commit()
    db.refresh(goal)

    # Check for milestone crossing after the update
    if goal.target_amount > 0:
        new_pct = int(goal.current_amount / goal.target_amount * 100)
        for milestone in (25, 50, 75, 100):
            if old_pct < milestone <= new_pct:
                from app.services.alert import trigger_goal_milestone_alert

                trigger_goal_milestone_alert(
                    db,
                    user_id=user_id,
                    goal_name=goal.name,
                    milestone_pct=milestone,
                )

    return goal


@router.delete("/{goal_id}", response_model=SavingsGoalResponse)
def delete_goal(
    user_id: UUID,
    goal_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> SavingsGoal:
    """Soft-delete a savings goal by setting is_active to False."""
    enforce_ownership(path_user_id=user_id, current_user=current_user)
    goal = _get_goal_or_404(db, user_id, goal_id)
    goal.is_active = False
    db.commit()
    db.refresh(goal)
    return goal
