"""Spending pattern analytics — savings health, discretionary behavior, and priority.

Computes scores reflecting how purchase decisions interact with a user's
savings trajectory, spending habits, and stated priorities.
"""

from decimal import Decimal
from typing import Any

from app.services.analytics.types import FactorResult


def _clamp(value: float, minimum: float = 0.0, maximum: float = 100.0) -> float:
    """Clamp a value to [minimum, maximum]."""
    return max(minimum, min(maximum, value))


def compute_savings_health(
    monthly_savings_actual: Decimal,
    monthly_income: Decimal,
    savings_goals: list[Any],
) -> FactorResult:
    """Compute savings health score.

    savings_rate = monthly_savings_actual / monthly_income
    base = clamp(savings_rate / 0.20 * 100, 0, 100)
    penalty = -15 if any high-priority goal < 50% funded.
    score = max(base + penalty, 0)

    Args:
        monthly_savings_actual: How much the user actually saves per month.
        monthly_income: Gross monthly income.
        savings_goals: List of SavingsGoal model objects with priority,
            current_amount, and target_amount attributes.

    Returns:
        A FactorResult with savings health score and raw metrics.
    """
    if monthly_income <= 0:
        savings_rate = 0.0
    else:
        savings_rate = float(monthly_savings_actual / monthly_income)

    # Base score: 20% savings rate = 100
    base = _clamp(savings_rate / 0.20 * 100.0, 0.0, 100.0)

    # Penalty for underfunded high-priority goals
    penalty = 0.0
    underfunded_goals: list[str] = []
    for goal in savings_goals:
        goal_priority = getattr(goal, "priority", "medium")
        current_amount = float(getattr(goal, "current_amount", 0))
        target_amount = float(getattr(goal, "target_amount", 1))

        if target_amount > 0:
            funded_pct = current_amount / target_amount
        else:
            funded_pct = 1.0

        if goal_priority == "high" and funded_pct < 0.50:
            penalty = -15.0
            goal_name = getattr(goal, "name", "unnamed goal")
            underfunded_goals.append(
                f"{goal_name} ({funded_pct:.0%} funded)"
            )

    score = int(_clamp(base + penalty, 0.0, 100.0))

    return FactorResult(
        score=score,
        raw_metrics={
            "savings_rate": round(savings_rate, 4),
            "base_score": round(base, 1),
            "penalty": penalty,
            "underfunded_high_priority_goals": underfunded_goals,
            "monthly_savings_actual": float(monthly_savings_actual),
            "monthly_income": float(monthly_income),
        },
        factor_name="savings_health",
    )


def compute_discretionary_score(
    discretionary_spending_avg: Decimal,
    monthly_income: Decimal,
    item_price: Decimal,
) -> FactorResult:
    """Compute discretionary spending behavior score.

    Evaluates how disciplined the user is with discretionary spending, and
    how significant the item price is relative to their typical discretionary
    budget.

    discretionary_ratio = discretionary_spending_avg / monthly_income
    item_as_pct = item_price / discretionary_spending_avg

    Base score tiers:
        ratio > 0.40 -> base = 30
        ratio > 0.25 -> base = 60
        else         -> base = 90

    Penalty based on item size relative to discretionary spending:
        item_as_pct > 1.0 -> -20
        item_as_pct > 0.5 -> -10
        else              -> 0

    Args:
        discretionary_spending_avg: Average monthly discretionary spending.
        monthly_income: Gross monthly income.
        item_price: Price of the item under consideration.

    Returns:
        A FactorResult with the discretionary score and raw metrics.
    """
    if monthly_income <= 0:
        discretionary_ratio = 1.0
    else:
        discretionary_ratio = float(discretionary_spending_avg / monthly_income)

    # Base score from discretionary ratio
    if discretionary_ratio > 0.40:
        base = 30.0
    elif discretionary_ratio > 0.25:
        # Interpolate between 60 (at 0.40) and 60 (at 0.25)
        base = 60.0
    else:
        base = 90.0

    # Penalty based on item price relative to discretionary spending
    if discretionary_spending_avg > 0:
        item_as_pct = float(item_price / discretionary_spending_avg)
    else:
        item_as_pct = 999.0

    if item_as_pct > 1.0:
        penalty = -20.0
    elif item_as_pct > 0.5:
        penalty = -10.0
    else:
        penalty = 0.0

    score = int(_clamp(base + penalty, 0.0, 100.0))

    return FactorResult(
        score=score,
        raw_metrics={
            "discretionary_ratio": round(discretionary_ratio, 4),
            "item_as_pct_of_discretionary": round(item_as_pct, 4),
            "base_score": base,
            "penalty": penalty,
            "discretionary_spending_avg": float(discretionary_spending_avg),
            "monthly_income": float(monthly_income),
            "item_price": float(item_price),
        },
        factor_name="discretionary",
    )


_URGENCY_WEIGHT: dict[str, float] = {
    "low": 0.6,
    "medium": 0.8,
    "high": 1.0,
    "critical": 1.2,
}


def compute_priority_score(
    user_priority: int,
    urgency: str,
    savings_goals: list[Any],
) -> FactorResult:
    """Compute purchase priority score.

    base = user_priority / 5 * 100
    urgency_weight = {low: 0.6, medium: 0.8, high: 1.0, critical: 1.2}
    goal_conflict penalty if competing goals exist

    The user_priority is a 1-5 integer where 5 is highest priority.

    Args:
        user_priority: User-assigned priority (1-5).
        urgency: Urgency level string ('low', 'medium', 'high', 'critical').
        savings_goals: List of SavingsGoal model objects to check for conflicts.

    Returns:
        A FactorResult with the priority score and raw metrics.
    """
    # Normalize user priority to 0-100
    clamped_priority = max(1, min(5, user_priority))
    base = (clamped_priority / 5.0) * 100.0

    # Apply urgency weight
    weight = _URGENCY_WEIGHT.get(urgency.lower(), 0.8)
    weighted = base * weight

    # Goal conflict penalty
    goal_penalty = 0.0
    competing_goals: list[str] = []
    for goal in savings_goals:
        goal_priority = getattr(goal, "priority", "medium")
        current_amount = float(getattr(goal, "current_amount", 0))
        target_amount = float(getattr(goal, "target_amount", 1))

        if target_amount > 0:
            funded_pct = current_amount / target_amount
        else:
            funded_pct = 1.0

        # If there's a high-priority goal that's less than 75% funded,
        # this purchase competes for resources
        if goal_priority == "high" and funded_pct < 0.75:
            goal_name = getattr(goal, "name", "unnamed goal")
            competing_goals.append(
                f"{goal_name} ({funded_pct:.0%} funded)"
            )

    if competing_goals:
        goal_penalty = -10.0

    score = int(_clamp(weighted + goal_penalty, 0.0, 100.0))

    return FactorResult(
        score=score,
        raw_metrics={
            "user_priority": user_priority,
            "urgency": urgency,
            "urgency_weight": weight,
            "base_score": round(base, 1),
            "weighted_score": round(weighted, 1),
            "goal_penalty": goal_penalty,
            "competing_goals": competing_goals,
        },
        factor_name="priority",
    )
