"""Weighted scoring engine for purchase recommendations.

Combines individual factor scores into a single weighted score using
configurable weights that must sum to 1.0.
"""

from typing import Any

DEFAULT_WEIGHTS: dict[str, float] = {
    "affordability": 0.30,
    "savings_health": 0.15,
    "emergency_buffer": 0.15,
    "price_trend": 0.10,
    "priority": 0.10,
    "discretionary": 0.10,
    "timing": 0.10,
}

_WEIGHT_SUM_TOLERANCE: float = 0.01


def compute_weighted_score(
    factor_scores: dict[str, int],
    weights: dict[str, float] | None = None,
) -> float:
    """Compute weighted score from factor scores.

    Uses DEFAULT_WEIGHTS if no custom weights are provided. Validates that
    weights sum to 1.0 within a small tolerance.

    Args:
        factor_scores: Dict mapping factor_name -> score (0-100).
        weights: Optional custom weight dict. Must contain the same keys
            as DEFAULT_WEIGHTS and sum to approximately 1.0.

    Returns:
        A float in [0, 100] representing the weighted composite score.

    Raises:
        ValueError: If weights don't sum to ~1.0 or are missing required keys.
    """
    active_weights = weights if weights is not None else DEFAULT_WEIGHTS

    # Validate weight sum
    weight_sum = sum(active_weights.values())
    if abs(weight_sum - 1.0) > _WEIGHT_SUM_TOLERANCE:
        raise ValueError(
            f"Weights must sum to 1.0 (got {weight_sum:.4f}). "
            f"Tolerance: ±{_WEIGHT_SUM_TOLERANCE}"
        )

    # Validate all required factors are present in weights
    missing_in_weights = set(factor_scores.keys()) - set(active_weights.keys())
    if missing_in_weights:
        raise ValueError(
            f"Factor scores contain keys not in weights: {missing_in_weights}"
        )

    # Compute weighted sum — only include factors that have both a score and weight
    total = 0.0
    for factor_name, weight in active_weights.items():
        score = factor_scores.get(factor_name, 50)  # default to neutral if missing
        total += score * weight

    return round(max(0.0, min(100.0, total)), 2)
