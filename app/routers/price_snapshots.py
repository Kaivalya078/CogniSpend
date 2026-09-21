"""Price-snapshot endpoints.

Captures point-in-time price observations for a purchase item and
retrieves the full price history.
"""

from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.dependencies import get_current_user, get_db, enforce_ownership
from app.models.user import User
from app.models.price_snapshot import PriceSnapshot
from app.schemas.price_snapshot import PriceSnapshotCreate, PriceSnapshotResponse
from app.services.pricing.snapshots import create_price_snapshot

router = APIRouter(
    prefix="/users/{user_id}/purchases/{purchase_id}/prices",
    tags=["Price Snapshots"],
)


@router.post(
    "/",
    response_model=PriceSnapshotResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_snapshot(
    user_id: UUID,
    purchase_id: UUID,
    payload: PriceSnapshotCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PriceSnapshot:
    """Record a new price snapshot for the purchase item.

    Delegates to the pricing_snapshots service which may perform
    additional validation or enrichment.
    """
    enforce_ownership(path_user_id=user_id, current_user=current_user)
    snapshot = create_price_snapshot(
        db,
        purchase_item_id=purchase_id,
        data=payload,
    )
    return snapshot


@router.get("/", response_model=list[PriceSnapshotResponse])
def list_price_history(
    user_id: UUID,
    purchase_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[PriceSnapshot]:
    """Return the price history for a purchase item, newest first."""
    enforce_ownership(path_user_id=user_id, current_user=current_user)
    stmt = (
        select(PriceSnapshot)
        .where(PriceSnapshot.purchase_item_id == purchase_id)
        .order_by(PriceSnapshot.created_at.desc())
    )
    return list(db.execute(stmt).scalars().all())
