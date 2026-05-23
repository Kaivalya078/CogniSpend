"""Cashflow volatility and timing analytics.

Evaluates whether now is a good time to make a purchase by analyzing
recent cashflow trends, upcoming commitment spikes, and savings goal
deadlines.
"""

from datetime import date, timedelta
from decimal import Decimal
from typing import Any

from app.services.analytics.types import FactorResult


def _clamp(value: float, minimum: float = 0.0, maximum: float = 100.0) -> float:
    """Clamp a value to [minimum, maximum]."""
    return max(minimum, min(maximum, value))


def _compute_fcf_slope(profiles: list[Any]) -> float:
    """Compute the slope of monthly_free_cash_flow across recent profiles.

    Uses a simple first-to-last comparison normalized to the average,
    avoiding full regression for this lightweight check.

    Args:
        profiles: List of financial profile objects sorted newest-first,
            each with a monthly_free_cash_flow attribute.

    Returns:
        Positive value if FCF is trending up, negative if down, 0 if flat.
    """
    if len(profiles) < 2:
        return 0.0

    # Profiles are newest-first, so reverse for chronological order
    chronological = list(reversed(profiles))
    fcf_values = [float(p.monthly_free_cash_flow) for p in chronological]

    # Simple trend: compare average of last half vs first half
    mid = len(fcf_values) // 2
    first_half_avg = sum(fcf_values[:mid]) / mid if mid > 0 else 0.0
    second_half_avg = (
        sum(fcf_values[mid:]) / len(fcf_values[mid:])
        if len(fcf_values[mid:]) > 0
        else 0.0
    )

    overall_avg = sum(fcf_values) / len(fcf_values) if fcf_values else 1.0
    if overall_avg == 0:
        overall_avg = 1.0

    return (second_half_avg - first_half_avg) / abs(overall_avg)


def _has_upcoming_spike(
    recurring_commitments: list[Any],
    days_ahead: int = 30,
) -> bool:
    """Check if any recurring commitment has a spike in the next N days.

    A spike is defined as any single commitment whose monthly_equivalent
    is more than 2x the median commitment.

    Args:
        recurring_commitments: List of recurring commitment model objects
            with monthly_equivalent and optionally next_due_date attributes.
        days_ahead: Number of days to look ahead for spikes.

    Returns:
        True if a spike is detected, False otherwise.
    """
    if len(recurring_commitments) < 2:
        return False

    amounts = sorted([float(c.monthly_equivalent) for c in recurring_commitments])
    median_idx = len(amounts) // 2
    median = amounts[median_idx]

    if median <= 0:
        return False

    today = date.today()
    cutoff = today + timedelta(days=days_ahead)

    for commitment in recurring_commitments:
        amount = float(commitment.monthly_equivalent)
        # Check if this commitment is unusually large
        if amount > median * 2:
            # If the commitment has a next_due_date, check if it's upcoming
            next_due = getattr(commitment, "next_due_date", None)
            if next_due is not None:
                if today <= next_due <= cutoff:
                    return True
            else:
                # No due date — conservatively count it
                return True

    return False


def _has_near_term_goal_deadline(
    savings_goals: list[Any],
    days_ahead: int = 90,
) -> bool:
    """Check if any savings goal has a target_date within N days.

    Args:
        savings_goals: List of SavingsGoal model objects with optional
            target_date attribute.
        days_ahead: Number of days to look ahead.

    Returns:
        True if any active goal has an approaching deadline.
    """
    today = date.today()
    cutoff = today + timedelta(days=days_ahead)

    for goal in savings_goals:
        target_date = getattr(goal, "target_date", None)
        if target_date is not None and today <= target_date <= cutoff:
            return True

    return False


def compute_timing_score(
    financial_profiles: list[Any],
    savings_goals: list[Any],
    recurring_commitments: list[Any],
) -> FactorResult:
    """Compute timing score indicating whether now is a good time to buy.

    Algorithm:
        base = 50 (neutral)
        recent_cashflow_trend: slope of last profiles' FCF
            if positive: +15
            if negative: -15
        upcoming_commitment_spike (any commitment > 2x normal in next 30 days): -20
        no savings goal with target_date within 90 days: +10

    Score = clamp(base + adjustments, 0, 100)

    Args:
        financial_profiles: Recent financial profile snapshots (newest first).
        savings_goals: Active savings goals.
        recurring_commitments: Active recurring commitments.

    Returns:
        A FactorResult with the timing score and raw metrics.
    """
    base = 50.0
    adjustments: dict[str, float] = {}

    # 1. Cashflow trend analysis
    fcf_slope = _compute_fcf_slope(financial_profiles)
    if fcf_slope > 0.05:
        adjustments["cashflow_trend"] = 15.0
    elif fcf_slope < -0.05:
        adjustments["cashflow_trend"] = -15.0
    else:
        adjustments["cashflow_trend"] = 0.0

    # 2. Upcoming commitment spikes
    has_spike = _has_upcoming_spike(recurring_commitments, days_ahead=30)
    if has_spike:
        adjustments["commitment_spike"] = -20.0
    else:
        adjustments["commitment_spike"] = 0.0

    # 3. Near-term savings goal deadlines
    has_goal_deadline = _has_near_term_goal_deadline(savings_goals, days_ahead=90)
    if not has_goal_deadline:
        adjustments["no_goal_deadline_pressure"] = 10.0
    else:
        adjustments["no_goal_deadline_pressure"] = 0.0

    total_adjustment = sum(adjustments.values())
    score = int(_clamp(base + total_adjustment, 0.0, 100.0))

    return FactorResult(
        score=score,
        raw_metrics={
            "base_score": base,
            "fcf_slope": round(fcf_slope, 4),
            "has_commitment_spike": has_spike,
            "has_near_term_goal_deadline": has_goal_deadline,
            "adjustments": adjustments,
            "total_adjustment": total_adjustment,
            "profiles_analyzed": len(financial_profiles),
        },
        factor_name="timing",
    )
