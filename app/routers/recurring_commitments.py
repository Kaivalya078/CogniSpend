"""Recurring financial-commitment endpoints.

Handles CRUD for recurring expenses such as subscriptions, loan payments,
and other periodic obligations.  The monthly_equivalent is computed from the
amount and frequency on creation/update.
"""

from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.dependencies import get_current_user, get_db, enforce_ownership
from app.models.recurring_commitment import RecurringCommitment
from app.models.user import User
from app.schemas.recurring_commitment import (
    RecurringCommitmentCreate,
    RecurringCommitmentResponse,
    RecurringCommitmentUpdate,
)

router = APIRouter(
    prefix="/users/{user_id}/commitments",
    tags=["Recurring Commitments"],
)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_FREQUENCY_DIVISORS: dict[str, int] = {
    "monthly": 1,
    "quarterly": 3,
    "annual": 12,
}


def _compute_monthly_equivalent(amount: Decimal, frequency: str) -> Decimal:
    """Derive the normalised monthly cost from a raw amount + frequency."""
    divisor = _FREQUENCY_DIVISORS.get(frequency)
    if divisor is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Unsupported frequency '{frequency}'. "
            f"Must be one of: {', '.join(_FREQUENCY_DIVISORS)}",
        )
    return (amount / divisor).quantize(Decimal("0.01"))


def _get_commitment_or_404(
    db: Session, user_id: UUID, commitment_id: UUID
) -> RecurringCommitment:
    """Fetch a commitment scoped to a user, or raise 404."""
    stmt = select(RecurringCommitment).where(
        RecurringCommitment.id == commitment_id,
        RecurringCommitment.user_id == user_id,
    )
    commitment = db.execute(stmt).scalar_one_or_none()
    if commitment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Commitment {commitment_id} not found for user {user_id}",
        )
    return commitment


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.post(
    "/",
    response_model=RecurringCommitmentResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_commitment(
    user_id: UUID,
    payload: RecurringCommitmentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> RecurringCommitment:
    """Create a new recurring commitment with computed monthly equivalent."""
    enforce_ownership(path_user_id=user_id, current_user=current_user)
    monthly_eq = _compute_monthly_equivalent(payload.amount, payload.frequency)
    commitment = RecurringCommitment(
        **payload.model_dump(),
        user_id=user_id,
        monthly_equivalent=monthly_eq,
    )
    db.add(commitment)
    db.commit()
    db.refresh(commitment)
    return commitment


@router.get("/", response_model=list[RecurringCommitmentResponse])
def list_active_commitments(
    user_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[RecurringCommitment]:
    """List all active recurring commitments for a user."""
    enforce_ownership(path_user_id=user_id, current_user=current_user)
    stmt = (
        select(RecurringCommitment)
        .where(
            RecurringCommitment.user_id == user_id,
            RecurringCommitment.is_active == True,  # noqa: E712
        )
        .order_by(RecurringCommitment.created_at.desc())
    )
    return list(db.execute(stmt).scalars().all())


@router.patch("/{commitment_id}", response_model=RecurringCommitmentResponse)
def update_commitment(
    user_id: UUID,
    commitment_id: UUID,
    payload: RecurringCommitmentUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> RecurringCommitment:
    """Partially update a recurring commitment.

    If amount or frequency change, monthly_equivalent is recomputed.
    """
    enforce_ownership(path_user_id=user_id, current_user=current_user)
    commitment = _get_commitment_or_404(db, user_id, commitment_id)
    update_data = payload.model_dump(exclude_unset=True)

    for field, value in update_data.items():
        setattr(commitment, field, value)

    # Recompute monthly equivalent when amount or frequency changed
    if "amount" in update_data or "frequency" in update_data:
        commitment.monthly_equivalent = _compute_monthly_equivalent(
            commitment.amount, commitment.frequency
        )

    db.commit()
    db.refresh(commitment)
    return commitment


@router.delete(
    "/{commitment_id}",
    response_model=RecurringCommitmentResponse,
)
def delete_commitment(
    user_id: UUID,
    commitment_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> RecurringCommitment:
    """Soft-delete a recurring commitment by setting is_active to False."""
    enforce_ownership(path_user_id=user_id, current_user=current_user)
    commitment = _get_commitment_or_404(db, user_id, commitment_id)
    commitment.is_active = False
    db.commit()
    db.refresh(commitment)
    return commitment
