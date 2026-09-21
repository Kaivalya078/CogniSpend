"""Purchase-item management endpoints.

Provides CRUD for items a user is considering buying, with optional
filtering by active status and category.  The detail view eagerly
includes associated price snapshots.
"""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.dependencies import get_current_user, get_db, enforce_ownership
from app.models.purchase_item import PurchaseItem
from app.models.user import User
from app.schemas.purchase_item import (
    PurchaseItemCreate,
    PurchaseItemResponse,
    PurchaseItemUpdate,
)

router = APIRouter(
    prefix="/users/{user_id}/purchases",
    tags=["Purchase Items"],
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _get_purchase_or_404(
    db: Session,
    user_id: UUID,
    purchase_id: UUID,
    *,
    load_snapshots: bool = False,
) -> PurchaseItem:
    """Fetch a purchase item scoped to the user, or raise 404."""
    stmt = select(PurchaseItem).where(
        PurchaseItem.id == purchase_id,
        PurchaseItem.user_id == user_id,
    )
    if load_snapshots:
        stmt = stmt.options(
            selectinload(PurchaseItem.price_snapshots)
        )
    item = db.execute(stmt).scalar_one_or_none()
    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Purchase item {purchase_id} not found for user {user_id}",
        )
    return item


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.post(
    "/",
    response_model=PurchaseItemResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_purchase(
    user_id: UUID,
    payload: PurchaseItemCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PurchaseItem:
    """Create a new purchase item the user is considering."""
    enforce_ownership(path_user_id=user_id, current_user=current_user)
    item = PurchaseItem(**payload.model_dump(), user_id=user_id)
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.get("/", response_model=list[PurchaseItemResponse])
def list_purchases(
    user_id: UUID,
    is_active: bool | None = Query(None, description="Filter by active status"),
    category: str | None = Query(None, description="Filter by category"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[PurchaseItem]:
    """List purchase items with optional filters."""
    enforce_ownership(path_user_id=user_id, current_user=current_user)
    stmt = select(PurchaseItem).where(PurchaseItem.user_id == user_id)

    if is_active is not None:
        stmt = stmt.where(PurchaseItem.is_active == is_active)
    if category is not None:
        stmt = stmt.where(PurchaseItem.category == category)

    stmt = stmt.order_by(PurchaseItem.created_at.desc())
    return list(db.execute(stmt).scalars().all())


@router.get("/{purchase_id}", response_model=PurchaseItemResponse)
def get_purchase(
    user_id: UUID,
    purchase_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PurchaseItem:
    """Retrieve a single purchase item including its price-snapshot history."""
    enforce_ownership(path_user_id=user_id, current_user=current_user)
    return _get_purchase_or_404(db, user_id, purchase_id, load_snapshots=True)


@router.patch("/{purchase_id}", response_model=PurchaseItemResponse)
def update_purchase(
    user_id: UUID,
    purchase_id: UUID,
    payload: PurchaseItemUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PurchaseItem:
    """Partially update a purchase item."""
    enforce_ownership(path_user_id=user_id, current_user=current_user)
    item = _get_purchase_or_404(db, user_id, purchase_id)
    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(item, field, value)
    db.commit()
    db.refresh(item)
    return item


@router.delete("/{purchase_id}", response_model=PurchaseItemResponse)
def delete_purchase(
    user_id: UUID,
    purchase_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PurchaseItem:
    """Soft-delete a purchase item by setting is_active to False."""
    enforce_ownership(path_user_id=user_id, current_user=current_user)
    item = _get_purchase_or_404(db, user_id, purchase_id)
    item.is_active = False
    db.commit()
    db.refresh(item)
    return item
