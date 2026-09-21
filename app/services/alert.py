"""
Alert service — CRUD operations and trigger logic for user alerts.

Provides helper functions to create alerts for various system events
(price drops, verdict changes, budget warnings, goal milestones) and
query/update existing alerts.
"""

from decimal import Decimal
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models.alert import Alert
from app.schemas.alert import AlertCreate


# ---------------------------------------------------------------------------
# Core CRUD
# ---------------------------------------------------------------------------


def create_alert(db: Session, *, user_id: UUID, data: AlertCreate) -> Alert:
    """Persist a new alert for the given user."""
    alert = Alert(
        user_id=user_id,
        **data.model_dump(),
    )
    db.add(alert)
    db.commit()
    db.refresh(alert)
    return alert


def list_alerts(
    db: Session,
    *,
    user_id: UUID,
    unread_only: bool = False,
    skip: int = 0,
    limit: int = 50,
) -> list[Alert]:
    """Return alerts for a user, optionally filtered to unread only."""
    stmt = (
        select(Alert)
        .where(Alert.user_id == user_id)
    )
    if unread_only:
        stmt = stmt.where(Alert.is_read == False)  # noqa: E712
    stmt = stmt.order_by(Alert.created_at.desc()).offset(skip).limit(limit)
    return list(db.execute(stmt).scalars().all())


def count_unread(db: Session, *, user_id: UUID) -> int:
    """Return the count of unread alerts for a user."""
    from sqlalchemy import func

    stmt = (
        select(func.count())
        .select_from(Alert)
        .where(Alert.user_id == user_id, Alert.is_read == False)  # noqa: E712
    )
    return db.execute(stmt).scalar_one()


def mark_as_read(db: Session, *, alert_id: UUID, user_id: UUID) -> Alert | None:
    """Mark a specific alert as read. Returns the alert or None if not found."""
    stmt = select(Alert).where(Alert.id == alert_id, Alert.user_id == user_id)
    alert = db.execute(stmt).scalar_one_or_none()
    if alert is None:
        return None
    alert.is_read = True
    db.commit()
    db.refresh(alert)
    return alert


def mark_all_as_read(db: Session, *, user_id: UUID) -> int:
    """Mark all unread alerts as read for a user. Returns count updated."""
    stmt = (
        update(Alert)
        .where(Alert.user_id == user_id, Alert.is_read == False)  # noqa: E712
        .values(is_read=True)
    )
    result = db.execute(stmt)
    db.commit()
    return result.rowcount


# ---------------------------------------------------------------------------
# Alert triggers — called by other services/routers
# ---------------------------------------------------------------------------


def trigger_price_drop_alert(
    db: Session,
    *,
    user_id: UUID,
    purchase_item_id: UUID,
    item_name: str,
    old_price: Decimal,
    new_price: Decimal,
) -> Alert:
    """Create an alert when a tracked item's price drops significantly."""
    drop_pct = ((old_price - new_price) / old_price * 100).quantize(Decimal("0.1"))
    data = AlertCreate(
        alert_type="price_drop",
        severity="info",
        title=f"Price drop on {item_name}",
        message=(
            f"The price of {item_name} dropped from "
            f"${old_price:,.2f} to ${new_price:,.2f} "
            f"(-{drop_pct}%). This might be a good time to buy."
        ),
        purchase_item_id=purchase_item_id,
    )
    return create_alert(db, user_id=user_id, data=data)


def trigger_verdict_change_alert(
    db: Session,
    *,
    user_id: UUID,
    purchase_item_id: UUID,
    recommendation_id: UUID,
    item_name: str,
    old_verdict: str,
    new_verdict: str,
) -> Alert:
    """Create an alert when a purchase item's recommendation verdict changes."""
    # Determine severity based on direction
    positive_verdicts = ("buy_now", "reasonable")
    if new_verdict in positive_verdicts and old_verdict not in positive_verdicts:
        severity = "info"
        direction = "improved"
    elif old_verdict in positive_verdicts and new_verdict not in positive_verdicts:
        severity = "warning"
        direction = "declined"
    else:
        severity = "info"
        direction = "changed"

    data = AlertCreate(
        alert_type="verdict_change",
        severity=severity,
        title=f"Verdict {direction} for {item_name}",
        message=(
            f"The recommendation for {item_name} has {direction} "
            f"from '{old_verdict}' to '{new_verdict}'."
        ),
        purchase_item_id=purchase_item_id,
        recommendation_id=recommendation_id,
    )
    return create_alert(db, user_id=user_id, data=data)


def trigger_budget_warning_alert(
    db: Session,
    *,
    user_id: UUID,
    message: str,
    severity: str = "warning",
) -> Alert:
    """Create a budget warning alert (e.g., low emergency fund, high commitment ratio)."""
    data = AlertCreate(
        alert_type="budget_warning",
        severity=severity,
        title="Budget Warning",
        message=message,
    )
    return create_alert(db, user_id=user_id, data=data)


def trigger_goal_milestone_alert(
    db: Session,
    *,
    user_id: UUID,
    goal_name: str,
    milestone_pct: int,
) -> Alert:
    """Create an alert when a savings goal hits a milestone (25%, 50%, 75%, 100%)."""
    if milestone_pct >= 100:
        title = f"🎉 Goal achieved: {goal_name}"
        message = f"Congratulations! You've reached your savings goal for {goal_name}!"
        severity = "info"
    else:
        title = f"Savings milestone: {goal_name}"
        message = f"You've reached {milestone_pct}% of your savings goal for {goal_name}. Keep going!"
        severity = "info"

    data = AlertCreate(
        alert_type="goal_milestone",
        severity=severity,
        title=title,
        message=message,
    )
    return create_alert(db, user_id=user_id, data=data)
