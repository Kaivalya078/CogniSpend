"""Price snapshot CRUD operations.

Creates price snapshots for purchase items and updates the item's
current_best_price when a new observation is recorded.
"""

from datetime import date
from decimal import Decimal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.price_snapshot import PriceSnapshot
from app.models.purchase_item import PurchaseItem
from app.schemas.price_snapshot import PriceSnapshotCreate
from app.services.alert import trigger_price_drop_alert

# Minimum price drop percentage to trigger an alert (avoids noise)
_PRICE_DROP_ALERT_THRESHOLD = Decimal("0.05")  # 5%


def create_price_snapshot(
    db: Session,
    purchase_item_id: UUID,
    data: PriceSnapshotCreate,
) -> PriceSnapshot:
    """Create a new price snapshot and update the purchase item's current_best_price.

    If the new snapshot's price is lower than the item's current_best_price
    (or there is no current best), the item is updated.  When the price drops
    by ≥5% from the previous best, a price-drop alert is triggered.

    Args:
        db: SQLAlchemy database session.
        purchase_item_id: The purchase item to attach the snapshot to.
        data: Price snapshot creation data.

    Returns:
        The newly created PriceSnapshot.

    Raises:
        ValueError: If the purchase item does not exist.
    """
    purchase_item = db.get(PurchaseItem, purchase_item_id)
    if purchase_item is None:
        raise ValueError(f"Purchase item {purchase_item_id} not found")

    snapshot = PriceSnapshot(
        purchase_item_id=purchase_item_id,
        price=data.price,
        source=data.source,
        observed_date=data.observed_date if data.observed_date is not None else date.today(),
        notes=data.notes,
    )
    db.add(snapshot)

    # Capture old price before potential update
    old_best_price = purchase_item.current_best_price

    # Update current_best_price on the purchase item if this is lower
    if (
        purchase_item.current_best_price is None
        or data.price < purchase_item.current_best_price
    ):
        purchase_item.current_best_price = data.price

    db.commit()
    db.refresh(snapshot)

    # Trigger price-drop alert if the drop is significant (≥5%)
    if old_best_price is not None and old_best_price > 0:
        drop_ratio = (old_best_price - data.price) / old_best_price
        if drop_ratio >= _PRICE_DROP_ALERT_THRESHOLD:
            trigger_price_drop_alert(
                db,
                user_id=purchase_item.user_id,
                purchase_item_id=purchase_item.id,
                item_name=purchase_item.name,
                old_price=old_best_price,
                new_price=data.price,
            )

    return snapshot


def get_price_history(
    db: Session,
    purchase_item_id: UUID,
) -> list[PriceSnapshot]:
    """Get all price snapshots for an item, ordered by observed_date.

    Args:
        db: SQLAlchemy database session.
        purchase_item_id: The purchase item whose price history to retrieve.

    Returns:
        A list of PriceSnapshot objects ordered chronologically.
    """
    return list(
        db.scalars(
            select(PriceSnapshot)
            .where(PriceSnapshot.purchase_item_id == purchase_item_id)
            .order_by(PriceSnapshot.observed_date.asc())
        ).all()
    )
