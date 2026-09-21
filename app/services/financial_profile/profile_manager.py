"""Financial profile CRUD and derived-field computation.

Handles creation of financial profile snapshots, derived metric computation,
history retrieval, and cashflow variance analysis.
"""

import statistics
from datetime import date
from decimal import Decimal
from uuid import UUID

from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.models.financial_profile import FinancialProfile
from app.models.recurring_commitment import RecurringCommitment
from app.schemas.financial_profile import FinancialProfileCreate
from app.services.financial_profile.validators import validate_financial_inputs


def compute_derived_fields(
    profile_data: FinancialProfileCreate,
    recurring_total: Decimal,
) -> dict:
    """Compute derived financial fields from raw inputs.

    Args:
        profile_data: The raw financial profile creation data.
        recurring_total: Sum of monthly-equivalent recurring commitments.

    Returns:
        A dict containing recurring_commitments_total, monthly_free_cash_flow,
        emergency_buffer_months, and monthly_savings_rate.
    """
    monthly_free_cash_flow = (
        profile_data.monthly_income
        - profile_data.fixed_expenses
        - recurring_total
    )

    essential_expenses = profile_data.fixed_expenses + recurring_total

    if essential_expenses > 0:
        emergency_buffer_months = (
            profile_data.emergency_fund_balance / essential_expenses
        )
    else:
        emergency_buffer_months = Decimal("999")

    if profile_data.monthly_income > 0:
        monthly_savings_rate = (
            profile_data.monthly_savings_actual / profile_data.monthly_income
        )
    else:
        monthly_savings_rate = Decimal("0")

    return {
        "recurring_commitments_total": recurring_total,
        "monthly_free_cash_flow": monthly_free_cash_flow,
        "emergency_buffer_months": emergency_buffer_months,
        "monthly_savings_rate": monthly_savings_rate,
    }


def get_recurring_total(db: Session, user_id: UUID) -> Decimal:
    """Sum monthly_equivalent of all active recurring commitments for a user.

    Args:
        db: SQLAlchemy database session.
        user_id: The user whose commitments to sum.

    Returns:
        Total monthly-equivalent of active recurring commitments, or Decimal('0')
        if none exist.
    """
    result = db.execute(
        select(func.coalesce(func.sum(RecurringCommitment.monthly_equivalent), 0))
        .where(RecurringCommitment.user_id == user_id)
        .where(RecurringCommitment.is_active.is_(True))
    ).scalar_one()
    return Decimal(str(result))


def create_financial_profile(
    db: Session,
    user_id: UUID,
    data: FinancialProfileCreate,
) -> FinancialProfile:
    """Create a new financial profile snapshot, marking previous as non-current.

    Steps:
        1. Validate inputs.
        2. Get recurring total.
        3. Compute derived fields.
        4. Mark previous profile as is_current=False.
        5. Create new profile with is_current=True.
        6. Compute cashflow_variance from recent snapshots.

    Args:
        db: SQLAlchemy database session.
        user_id: The owning user's ID.
        data: Financial profile creation data.

    Returns:
        The newly created FinancialProfile.

    Raises:
        ValueError: If input validation fails.
    """
    # 1. Validate inputs
    warnings = validate_financial_inputs(
        monthly_income=data.monthly_income,
        fixed_expenses=data.fixed_expenses,
        emergency_fund_balance=data.emergency_fund_balance,
        monthly_savings_actual=data.monthly_savings_actual,
        discretionary_spending_avg=getattr(data, "discretionary_spending_avg", None),
    )

    # 2. Get recurring total
    recurring_total = get_recurring_total(db, user_id)

    # 3. Compute derived fields
    derived = compute_derived_fields(data, recurring_total)

    # 4. Mark previous profile as is_current=False
    db.execute(
        select(FinancialProfile)
        .where(FinancialProfile.user_id == user_id)
        .where(FinancialProfile.is_current.is_(True))
    )
    previous_profiles = db.scalars(
        select(FinancialProfile)
        .where(FinancialProfile.user_id == user_id)
        .where(FinancialProfile.is_current.is_(True))
    ).all()
    for prev in previous_profiles:
        prev.is_current = False

    # 5. Create new profile with is_current=True
    profile = FinancialProfile(
        user_id=user_id,
        monthly_income=data.monthly_income,
        fixed_expenses=data.fixed_expenses,
        emergency_fund_balance=data.emergency_fund_balance,
        monthly_savings_target=data.monthly_savings_target,
        monthly_savings_actual=data.monthly_savings_actual,
        discretionary_spending_avg=data.discretionary_spending_avg,
        is_current=True,
        effective_date=data.effective_date if data.effective_date is not None else date.today(),
        recurring_commitments_total=derived["recurring_commitments_total"],
        monthly_free_cash_flow=derived["monthly_free_cash_flow"],
        emergency_buffer_months=derived["emergency_buffer_months"],
        monthly_savings_rate=derived["monthly_savings_rate"],
    )
    db.add(profile)
    db.flush()

    # 6. Compute cashflow_variance from recent snapshots
    cashflow_var = compute_cashflow_variance(db, user_id, min_snapshots=3)
    if cashflow_var is not None:
        profile.cashflow_variance = cashflow_var

    db.commit()
    db.refresh(profile)

    # ---------------------------------------------------------------
    # Budget warning alerts
    # ---------------------------------------------------------------
    _check_budget_warnings(db, user_id=user_id, profile=profile)

    return profile


def _check_budget_warnings(
    db: Session,
    *,
    user_id: UUID,
    profile: FinancialProfile,
) -> None:
    """Evaluate the new profile and fire budget-warning alerts as needed.

    Thresholds:
        - Emergency buffer < 1 month  → critical
        - Emergency buffer < 3 months → warning
        - Negative free cash flow     → critical
        - Savings rate < 10%          → warning
    """
    from app.services.alert import trigger_budget_warning_alert

    if profile.emergency_buffer_months < Decimal("1"):
        trigger_budget_warning_alert(
            db,
            user_id=user_id,
            message=(
                "Your emergency fund covers less than 1 month of expenses. "
                "Consider building your emergency fund before making purchases."
            ),
            severity="critical",
        )
    elif profile.emergency_buffer_months < Decimal("3"):
        trigger_budget_warning_alert(
            db,
            user_id=user_id,
            message=(
                f"Your emergency fund covers "
                f"{profile.emergency_buffer_months:.1f} months. "
                "Financial experts recommend 3\u20136 months of expenses."
            ),
            severity="warning",
        )

    if profile.monthly_free_cash_flow < Decimal("0"):
        trigger_budget_warning_alert(
            db,
            user_id=user_id,
            message=(
                "Your monthly expenses exceed your income. "
                "Review your recurring commitments and fixed expenses."
            ),
            severity="critical",
        )

    if Decimal("0") <= profile.monthly_savings_rate < Decimal("0.10"):
        trigger_budget_warning_alert(
            db,
            user_id=user_id,
            message=(
                f"Your savings rate is "
                f"{profile.monthly_savings_rate * 100:.1f}%, "
                "below the recommended minimum of 10%."
            ),
            severity="warning",
        )


def get_current_profile(db: Session, user_id: UUID) -> FinancialProfile | None:
    """Get the current (most recent active) financial profile for a user.

    Args:
        db: SQLAlchemy database session.
        user_id: The user whose profile to retrieve.

    Returns:
        The current FinancialProfile, or None if no profile exists.
    """
    return db.scalars(
        select(FinancialProfile)
        .where(FinancialProfile.user_id == user_id)
        .where(FinancialProfile.is_current.is_(True))
        .order_by(FinancialProfile.created_at.desc())
        .limit(1)
    ).first()


def get_profile_history(
    db: Session,
    user_id: UUID,
    skip: int = 0,
    limit: int = 20,
) -> list[FinancialProfile]:
    """Get historical financial profiles for a user.

    Args:
        db: SQLAlchemy database session.
        user_id: The user whose profile history to retrieve.
        skip: Number of records to skip (for pagination).
        limit: Maximum number of records to return.

    Returns:
        A list of FinancialProfile snapshots, newest first.
    """
    return list(
        db.scalars(
            select(FinancialProfile)
            .where(FinancialProfile.user_id == user_id)
            .order_by(FinancialProfile.created_at.desc())
            .offset(skip)
            .limit(limit)
        ).all()
    )


def get_profile_by_id(db: Session, profile_id: UUID) -> FinancialProfile | None:
    """Get a specific financial profile by its ID.

    Args:
        db: SQLAlchemy database session.
        profile_id: The profile's primary key.

    Returns:
        The matching FinancialProfile, or None if not found.
    """
    return db.get(FinancialProfile, profile_id)


def compute_cashflow_variance(
    db: Session,
    user_id: UUID,
    min_snapshots: int = 3,
) -> Decimal | None:
    """Compute standard deviation of monthly_free_cash_flow across recent snapshots.

    This metric indicates cashflow volatility — higher variance means less
    predictable finances, which affects purchase-timing recommendations.

    Args:
        db: SQLAlchemy database session.
        user_id: The user whose variance to compute.
        min_snapshots: Minimum number of snapshots required. Returns None
            if fewer exist.

    Returns:
        The standard deviation as a Decimal, or None if insufficient data.
    """
    profiles = list(
        db.scalars(
            select(FinancialProfile)
            .where(FinancialProfile.user_id == user_id)
            .order_by(FinancialProfile.created_at.desc())
            .limit(12)  # use up to 12 months of data
        ).all()
    )

    if len(profiles) < min_snapshots:
        return None

    fcf_values = [float(p.monthly_free_cash_flow) for p in profiles]

    if len(fcf_values) < 2:
        return None

    variance = statistics.stdev(fcf_values)
    return Decimal(str(round(variance, 2)))
