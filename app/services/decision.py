"""Decision orchestration service — single-call purchase evaluation.

Coordinates the creation of a purchase item, initial price snapshot,
recommendation generation, and alert collection into one atomic
operation.
"""

from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.alert import Alert
from app.models.purchase_item import PurchaseItem
from app.models.recommendation import Recommendation
from app.schemas.decision import DecisionRequest
from app.schemas.price_snapshot import PriceSnapshotCreate
from app.services.pricing.snapshots import create_price_snapshot
from app.services.recommendation.orchestrator import generate_recommendation


def evaluate_purchase(
    db: Session,
    *,
    user_id: UUID,
    request: DecisionRequest,
) -> dict:
    """Single-call purchase evaluation.

    Orchestrates the full decision flow:
        1. Create the purchase item.
        2. Create an initial price snapshot at the given price.
        3. Generate the recommendation via the scoring pipeline.
        4. Fetch any alerts created during this flow.
        5. Return combined result dict.

    Args:
        db: SQLAlchemy database session.
        user_id: The authenticated user's ID.
        request: Validated DecisionRequest with item details.

    Returns:
        A dict with ``purchase_item``, ``recommendation``, and ``alerts``
        keys ready for ``DecisionResponse`` serialization.

    Raises:
        ValueError: If the user has no current financial profile.
    """
    # Record a timestamp before the flow so we can query for alerts
    # created during this evaluation.
    flow_start = datetime.now(timezone.utc)

    # 1. Create the purchase item
    item = PurchaseItem(
        user_id=user_id,
        name=request.name,
        category=request.category,
        target_price=request.price,
        current_best_price=request.price,
        url=request.url,
        user_priority=request.user_priority,
        urgency=request.urgency,
    )
    db.add(item)
    db.commit()
    db.refresh(item)

    # 2. Create an initial price snapshot
    snapshot_data = PriceSnapshotCreate(
        price=request.price,
        source="manual",
        notes="Initial price from decision flow",
    )
    create_price_snapshot(db, item.id, snapshot_data)

    # 3. Generate the recommendation (may raise ValueError if no
    #    financial profile exists — caller should handle this)
    generate_recommendation(db, user_id=user_id, purchase_item_id=item.id)

    # Fetch the persisted recommendation (most recent for this item)
    recommendation = db.execute(
        select(Recommendation)
        .where(
            Recommendation.user_id == user_id,
            Recommendation.purchase_item_id == item.id,
        )
        .order_by(Recommendation.created_at.desc())
        .limit(1)
    ).scalar_one()

    # 4. Fetch any alerts created during this flow
    alerts = list(
        db.execute(
            select(Alert)
            .where(
                Alert.user_id == user_id,
                Alert.created_at >= flow_start,
            )
            .order_by(Alert.created_at.asc())
        )
        .scalars()
        .all()
    )

    # 5. Refresh the item to pick up any updates (e.g. current_best_price)
    db.refresh(item)

    return {
        "purchase_item": item,
        "recommendation": recommendation,
        "alerts": alerts,
    }
