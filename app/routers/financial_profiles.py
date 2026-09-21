"""Financial profile management endpoints.

Supports creating profile snapshots, retrieving the current active profile,
viewing historical snapshots, and fetching a specific profile by ID.
"""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.dependencies import get_current_user, get_db, enforce_ownership
from app.models.user import User
from app.models.financial_profile import FinancialProfile
from app.schemas.financial_profile import (
    FinancialProfileCreate,
    FinancialProfileResponse,
)
from app.services.financial_profile.profile_manager import create_financial_profile

router = APIRouter(
    prefix="/users/{user_id}/financial-profile",
    tags=["Financial Profile"],
)


@router.post(
    "/",
    response_model=FinancialProfileResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_profile(
    user_id: UUID,
    payload: FinancialProfileCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> FinancialProfile:
    """Create a new financial-profile snapshot for the user.

    Delegates to the profile_manager service which handles deactivation of
    any previous active snapshot before persisting the new one.
    """
    enforce_ownership(path_user_id=user_id, current_user=current_user)
    profile = create_financial_profile(db, user_id=user_id, data=payload)
    return profile


@router.get("/current", response_model=FinancialProfileResponse)
def get_current_profile(
    user_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> FinancialProfile:
    """Return the currently active financial-profile snapshot."""
    enforce_ownership(path_user_id=user_id, current_user=current_user)
    stmt = (
        select(FinancialProfile)
        .where(
            FinancialProfile.user_id == user_id,
            FinancialProfile.is_current == True,  # noqa: E712
        )
        .order_by(FinancialProfile.created_at.desc())
        .limit(1)
    )
    profile = db.execute(stmt).scalar_one_or_none()
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No active financial profile found for user {user_id}",
        )
    return profile


@router.get("/history", response_model=list[FinancialProfileResponse])
def list_profile_history(
    user_id: UUID,
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(20, ge=1, le=100, description="Max records to return"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[FinancialProfile]:
    """List historical financial-profile snapshots, newest first."""
    enforce_ownership(path_user_id=user_id, current_user=current_user)
    stmt = (
        select(FinancialProfile)
        .where(FinancialProfile.user_id == user_id)
        .order_by(FinancialProfile.created_at.desc())
        .offset(skip)
        .limit(limit)
    )
    return list(db.execute(stmt).scalars().all())


@router.get("/{profile_id}", response_model=FinancialProfileResponse)
def get_profile(
    user_id: UUID,
    profile_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> FinancialProfile:
    """Retrieve a specific financial-profile snapshot."""
    enforce_ownership(path_user_id=user_id, current_user=current_user)
    stmt = select(FinancialProfile).where(
        FinancialProfile.id == profile_id,
        FinancialProfile.user_id == user_id,
    )
    profile = db.execute(stmt).scalar_one_or_none()
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Financial profile {profile_id} not found for user {user_id}",
        )
    return profile
