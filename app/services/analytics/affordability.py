"""Affordability and emergency-buffer analytics.

Computes how affordable a purchase is relative to the user's free cash
flow, and how healthy the emergency fund is relative to essential expenses.
"""

from decimal import Decimal
from typing import Any

from app.services.analytics.types import FactorResult


def interpolate_score(
    value: float,
    bands: list[tuple[float, int]],
) -> int:
    """Linearly interpolate a score from a list of (threshold, score) bands.

    Bands must be sorted ascending by threshold. Values below the first
    threshold receive the first score; values above the last threshold
    receive the last score.

    Args:
        value: The raw metric value to map.
        bands: List of (threshold, score) tuples sorted by threshold ascending.

    Returns:
        An integer score interpolated between the appropriate band endpoints.
    """
    if not bands:
        return 50

    # Below the first threshold
    if value <= bands[0][0]:
        return bands[0][1]

    # Above the last threshold
    if value >= bands[-1][0]:
        return bands[-1][1]

    # Find the correct band and interpolate
    for i in range(len(bands) - 1):
        lower_thresh, lower_score = bands[i]
        upper_thresh, upper_score = bands[i + 1]

        if lower_thresh <= value <= upper_thresh:
            if upper_thresh == lower_thresh:
                return lower_score
            t = (value - lower_thresh) / (upper_thresh - lower_thresh)
            return int(round(lower_score + t * (upper_score - lower_score)))

    return bands[-1][1]


# Affordability bands: (ratio_threshold, score)
# Lower ratio = more affordable = higher score
_AFFORDABILITY_BANDS: list[tuple[float, int]] = [
    (0.00, 100),
    (0.25, 100),
    (0.50, 85),
    (1.00, 65),
    (2.00, 40),
    (3.00, 20),
    (5.00, 5),
]

# Emergency buffer bands: (months_threshold, score)
# More buffer months = higher score
_EMERGENCY_BUFFER_BANDS: list[tuple[float, int]] = [
    (0.0, 5),
    (1.0, 35),
    (3.0, 70),
    (6.0, 100),
]


def compute_affordability(
    item_price: Decimal,
    monthly_free_cash_flow: Decimal,
) -> FactorResult:
    """Compute affordability score.

    The affordability ratio is item_price / monthly_free_cash_flow. A lower
    ratio means the item is more affordable relative to available cash.

    Score mapping (linear interpolation within bands):
        ratio <= 0.25 -> 100
        ratio <= 0.50 -> 85
        ratio <= 1.00 -> 65
        ratio <= 2.00 -> 40
        ratio <= 3.00 -> 20
        ratio > 3.00  -> 5

    Args:
        item_price: The price of the item under consideration.
        monthly_free_cash_flow: User's monthly free cash flow.

    Returns:
        A FactorResult with the affordability score and raw metrics.
    """
    if monthly_free_cash_flow <= 0:
        # No free cash flow — worst-case affordability
        ratio = float("inf")
        score = 5
    else:
        ratio = float(item_price / monthly_free_cash_flow)
        score = interpolate_score(ratio, _AFFORDABILITY_BANDS)

    months_equivalent = ratio if ratio != float("inf") else 999.0

    return FactorResult(
        score=max(0, min(100, score)),
        raw_metrics={
            "affordability_ratio": round(ratio, 4) if ratio != float("inf") else 999.0,
            "item_price": float(item_price),
            "monthly_free_cash_flow": float(monthly_free_cash_flow),
            "months_of_fcf": round(months_equivalent, 2),
        },
        factor_name="affordability",
    )


def compute_emergency_buffer(
    emergency_fund_balance: Decimal,
    fixed_expenses: Decimal,
    recurring_total: Decimal,
) -> FactorResult:
    """Compute emergency buffer health score.

    buffer_months = emergency_fund_balance / (fixed_expenses + recurring_total)

    Score mapping (linear interpolation within bands):
        buffer >= 6 months -> 100
        buffer >= 3 months -> 70
        buffer >= 1 month  -> 35
        buffer < 1 month   -> 5

    Args:
        emergency_fund_balance: Current emergency fund balance.
        fixed_expenses: Monthly fixed expenses.
        recurring_total: Monthly recurring commitment total.

    Returns:
        A FactorResult with the emergency buffer score and raw metrics.
    """
    essential_expenses = fixed_expenses + recurring_total

    if essential_expenses <= 0:
        buffer_months = 999.0
        score = 100
    else:
        buffer_months = float(emergency_fund_balance / essential_expenses)
        score = interpolate_score(buffer_months, _EMERGENCY_BUFFER_BANDS)

    return FactorResult(
        score=max(0, min(100, score)),
        raw_metrics={
            "buffer_months": round(buffer_months, 2),
            "emergency_fund_balance": float(emergency_fund_balance),
            "essential_expenses": float(essential_expenses),
        },
        factor_name="emergency_buffer",
    )
