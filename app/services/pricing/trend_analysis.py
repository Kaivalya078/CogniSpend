"""Price trend analysis using linear regression.

Computes price trend direction, magnitude, and an urgency score from
historical price snapshots. Uses manual linear regression (no numpy).
"""

from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from typing import Any

MIN_SNAPSHOTS_FOR_TREND: int = 3
MIN_DAYS_FOR_TREND: int = 7


@dataclass
class PriceTrendResult:
    """Result of price-trend computation."""

    trend_direction: str  # 'falling_steeply', 'falling', 'stable', 'rising', 'rising_steeply'
    trend_magnitude_pct: float  # % change per week
    snapshot_count: int
    price_range: tuple[Decimal, Decimal]  # (min, max)
    has_sufficient_data: bool
    score: int  # 0-100 (higher = more urgency to buy)


def _linear_regression(xs: list[float], ys: list[float]) -> tuple[float, float]:
    """Compute slope and intercept of a least-squares linear regression.

    Manual implementation to avoid numpy dependency.

    Args:
        xs: Independent variable values.
        ys: Dependent variable values.

    Returns:
        (slope, intercept) tuple.
    """
    n = len(xs)
    sum_x = sum(xs)
    sum_y = sum(ys)
    sum_xy = sum(x * y for x, y in zip(xs, ys))
    sum_x2 = sum(x * x for x in xs)

    denominator = n * sum_x2 - sum_x * sum_x
    if denominator == 0:
        return 0.0, sum_y / n if n > 0 else 0.0

    slope = (n * sum_xy - sum_x * sum_y) / denominator
    intercept = (sum_y - slope * sum_x) / n
    return slope, intercept


def _classify_trend(pct_per_week: float) -> tuple[str, int]:
    """Classify trend direction and compute base score.

    Score mapping (rising price = higher urgency to buy = higher score):
        Falling steeply (> 1%/week drop): 30
        Falling mildly (0.2-1%/week drop): 40
        Stable (< 0.2%/week change): 60
        Rising mildly (0.2-1%/week rise): 70
        Rising steeply (> 1%/week rise): 85

    Linear interpolation is applied within each band.

    Args:
        pct_per_week: Percentage price change per week (positive = rising).

    Returns:
        (direction_string, score) tuple.
    """
    if pct_per_week <= -1.0:
        # Falling steeply: interpolate between 20 (at -3%) and 30 (at -1%)
        t = max(0.0, min(1.0, (pct_per_week + 3.0) / 2.0))
        score = int(20 + t * 10)
        return "falling_steeply", score
    elif pct_per_week <= -0.2:
        # Falling: interpolate between 30 (at -1%) and 50 (at -0.2%)
        t = (pct_per_week + 1.0) / 0.8
        score = int(30 + t * 20)
        return "falling", score
    elif pct_per_week <= 0.2:
        # Stable: interpolate between 50 (at -0.2%) and 60 (at +0.2%)
        t = (pct_per_week + 0.2) / 0.4
        score = int(50 + t * 10)
        return "stable", score
    elif pct_per_week <= 1.0:
        # Rising: interpolate between 60 (at +0.2%) and 75 (at +1%)
        t = (pct_per_week - 0.2) / 0.8
        score = int(60 + t * 15)
        return "rising", score
    else:
        # Rising steeply: interpolate between 75 (at +1%) and 90 (at +3%)
        t = min(1.0, (pct_per_week - 1.0) / 2.0)
        score = int(75 + t * 15)
        return "rising_steeply", score


def compute_price_trend(snapshots: list[Any]) -> PriceTrendResult:
    """Compute price trend from snapshots.

    Each snapshot must have `.price` (Decimal) and `.observed_date` (date)
    attributes.

    If fewer than MIN_SNAPSHOTS_FOR_TREND snapshots or fewer than
    MIN_DAYS_FOR_TREND days of data, returns a neutral score (50) with
    has_sufficient_data=False.

    Uses linear regression on (days_since_first, price) to determine the
    slope, then converts to weekly percentage change.

    Args:
        snapshots: List of price snapshot objects with price and observed_date.

    Returns:
        A PriceTrendResult with trend direction, magnitude, score, etc.
    """
    # Sort by observed_date
    sorted_snaps = sorted(snapshots, key=lambda s: s.observed_date)

    snapshot_count = len(sorted_snaps)
    if snapshot_count == 0:
        return PriceTrendResult(
            trend_direction="stable",
            trend_magnitude_pct=0.0,
            snapshot_count=0,
            price_range=(Decimal("0"), Decimal("0")),
            has_sufficient_data=False,
            score=50,
        )

    prices = [s.price for s in sorted_snaps]
    price_min = min(prices)
    price_max = max(prices)

    # Check minimum data requirements
    if snapshot_count < MIN_SNAPSHOTS_FOR_TREND:
        return PriceTrendResult(
            trend_direction="stable",
            trend_magnitude_pct=0.0,
            snapshot_count=snapshot_count,
            price_range=(price_min, price_max),
            has_sufficient_data=False,
            score=50,
        )

    first_date = sorted_snaps[0].observed_date
    last_date = sorted_snaps[-1].observed_date
    date_span_days = (last_date - first_date).days

    if date_span_days < MIN_DAYS_FOR_TREND:
        return PriceTrendResult(
            trend_direction="stable",
            trend_magnitude_pct=0.0,
            snapshot_count=snapshot_count,
            price_range=(price_min, price_max),
            has_sufficient_data=False,
            score=50,
        )

    # Build regression data
    xs = [float((s.observed_date - first_date).days) for s in sorted_snaps]
    ys = [float(s.price) for s in sorted_snaps]

    slope, intercept = _linear_regression(xs, ys)

    # Convert slope (price/day) to weekly percentage change
    avg_price = sum(ys) / len(ys)
    if avg_price == 0:
        pct_per_week = 0.0
    else:
        daily_pct = (slope / avg_price) * 100.0
        pct_per_week = daily_pct * 7.0

    direction, score = _classify_trend(pct_per_week)

    return PriceTrendResult(
        trend_direction=direction,
        trend_magnitude_pct=round(pct_per_week, 4),
        snapshot_count=snapshot_count,
        price_range=(price_min, price_max),
        has_sufficient_data=True,
        score=score,
    )
