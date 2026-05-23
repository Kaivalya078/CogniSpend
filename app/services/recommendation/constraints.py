"""Constraint engine for safety-first score adjustments.

Applies hard caps and floors to the raw weighted score based on critical
financial conditions. Safety constraints (caps) always win over
convenience constraints (floors).
"""

from dataclasses import dataclass
from typing import Any, Callable


@dataclass
class Constraint:
    """A single constraint rule that can cap or floor the score."""

    name: str
    condition: Callable[[dict[str, Any]], bool]  # takes context dict
    action: str  # 'cap' or 'floor'
    value: int  # cap or floor value
    reason: str  # human-readable explanation


DEFAULT_CONSTRAINTS: list[Constraint] = [
    Constraint(
        name="critical_emergency_buffer",
        condition=lambda ctx: ctx.get("buffer_months", 999) < 1.0,
        action="cap",
        value=30,
        reason="Emergency fund critically low — covers less than 1 month of expenses",
    ),
    Constraint(
        name="severe_affordability",
        condition=lambda ctx: (
            ctx.get("affordability_ratio", 0) > 3.0
            and not ctx.get("has_earmarked_savings", False)
        ),
        action="cap",
        value=20,
        reason="Purchase requires 3+ months of free cash flow with no savings allocated",
    ),
    Constraint(
        name="negative_savings_rate",
        condition=lambda ctx: ctx.get("savings_rate", 0) < 0,
        action="cap",
        value=15,
        reason="Currently spending more than earning",
    ),
    Constraint(
        name="trivial_purchase",
        condition=lambda ctx: ctx.get("affordability_ratio", 999) < 0.01,
        action="floor",
        value=80,
        reason="Trivial purchase relative to cash flow",
    ),
]


def apply_constraints(
    raw_score: float,
    context: dict[str, Any],
    constraints: list[Constraint] | None = None,
) -> tuple[int, list[str]]:
    """Apply constraints to raw score.

    Process:
        1. Evaluate all constraints against the context.
        2. Collect all triggered caps — take the minimum (strictest cap).
        3. Collect all triggered floors — take the maximum (most generous floor).
        4. If cap < floor, cap wins (safety-first principle).
        5. Apply the final cap/floor to the raw score.

    Args:
        raw_score: The weighted score before constraint application.
        context: Dict of financial metrics used by constraint conditions.
        constraints: Optional list of constraints. Uses DEFAULT_CONSTRAINTS
            if not provided.

    Returns:
        A tuple of (final_score, list_of_triggered_constraint_reasons).
    """
    active_constraints = constraints if constraints is not None else DEFAULT_CONSTRAINTS

    triggered_caps: list[tuple[int, str]] = []
    triggered_floors: list[tuple[int, str]] = []
    triggered_reasons: list[str] = []

    for constraint in active_constraints:
        try:
            if constraint.condition(context):
                if constraint.action == "cap":
                    triggered_caps.append((constraint.value, constraint.reason))
                elif constraint.action == "floor":
                    triggered_floors.append((constraint.value, constraint.reason))
                triggered_reasons.append(constraint.reason)
        except (KeyError, TypeError, ZeroDivisionError):
            # Constraint evaluation failed — skip silently
            continue

    final_score = int(round(raw_score))

    # Apply the most restrictive cap
    if triggered_caps:
        strictest_cap = min(value for value, _ in triggered_caps)
        final_score = min(final_score, strictest_cap)

    # Apply the most generous floor
    if triggered_floors:
        highest_floor = max(value for value, _ in triggered_floors)
        # Only raise the score, never lower it via floor
        if final_score < highest_floor:
            final_score = highest_floor

    # Safety-first: if cap and floor conflict, cap wins
    if triggered_caps and triggered_floors:
        strictest_cap = min(value for value, _ in triggered_caps)
        highest_floor = max(value for value, _ in triggered_floors)
        if strictest_cap < highest_floor:
            final_score = strictest_cap

    # Ensure bounds
    final_score = max(0, min(100, final_score))

    return final_score, triggered_reasons
