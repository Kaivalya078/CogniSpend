"""Alert management endpoints.

Provides listing, detail, mark-as-read, and bulk-mark-as-read
operations for user alerts.  All endpoints are protected by JWT
authentication with ownership enforcement.
"""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.dependencies import enforce_ownership, get_current_user, get_db
from app.models.alert import Alert
from app.models.user import User
from app.schemas.alert import AlertResponse, AlertUpdate
from app.services.alert import (
    count_unread,
    list_alerts,
    mark_all_as_read,
    mark_as_read,
)

router = APIRouter(
    prefix="/users/{user_id}/alerts",
    tags=["Alerts"],
)


@router.get("/", response_model=list[AlertResponse])
def list_user_alerts(
    user_id: UUID,
    unread_only: bool = Query(False, description="Filter to unread alerts only"),
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(50, ge=1, le=200, description="Max records to return"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[Alert]:
    """List alerts for the authenticated user, newest first."""
    enforce_ownership(path_user_id=user_id, current_user=current_user)
    return list_alerts(db, user_id=user_id, unread_only=unread_only, skip=skip, limit=limit)


@router.get("/unread-count")
def get_unread_count(
    user_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    """Return the number of unread alerts."""
    enforce_ownership(path_user_id=user_id, current_user=current_user)
    count = count_unread(db, user_id=user_id)
    return {"unread_count": count}


@router.get("/{alert_id}", response_model=AlertResponse)
def get_alert(
    user_id: UUID,
    alert_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Alert:
    """Retrieve a single alert by ID."""
    enforce_ownership(path_user_id=user_id, current_user=current_user)
    from sqlalchemy import select

    stmt = select(Alert).where(Alert.id == alert_id, Alert.user_id == user_id)
    alert = db.execute(stmt).scalar_one_or_none()
    if alert is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Alert {alert_id} not found for user {user_id}",
        )
    return alert


@router.patch("/{alert_id}", response_model=AlertResponse)
def update_alert(
    user_id: UUID,
    alert_id: UUID,
    payload: AlertUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Alert:
    """Update an alert (e.g., mark as read)."""
    enforce_ownership(path_user_id=user_id, current_user=current_user)
    from sqlalchemy import select

    stmt = select(Alert).where(Alert.id == alert_id, Alert.user_id == user_id)
    alert = db.execute(stmt).scalar_one_or_none()
    if alert is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Alert {alert_id} not found for user {user_id}",
        )
    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(alert, field, value)
    db.commit()
    db.refresh(alert)
    return alert


@router.post("/read-all", status_code=status.HTTP_200_OK)
def mark_all_read(
    user_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    """Mark all unread alerts as read for the user."""
    enforce_ownership(path_user_id=user_id, current_user=current_user)
    updated = mark_all_as_read(db, user_id=user_id)
    return {"marked_read": updated}
