"""Human-readable explanation generator for purchase recommendations.

Produces natural-language summaries, per-factor explanations, warnings,
and actionable suggestions from raw analytics data.
"""

from dataclasses import dataclass, field
from typing import Any


@dataclass
class RecommendationOutput:
    """Complete recommendation output with scores, explanations, and suggestions."""

    score: int
    verdict: str
    summary: str
    factor_scores: dict[str, int]
    factor_explanations: dict[str, str]
    warnings: list[str]
    suggestions: list[str]
    raw_metrics: dict[str, Any]


# ---------------------------------------------------------------------------
# Factor explanation templates
# Each entry: ((score_low, score_high), template_string)
# Templates use .format(**raw_metrics) for interpolation.
# ---------------------------------------------------------------------------

AFFORDABILITY_TEMPLATES: list[tuple[tuple[int, int], str]] = [
    (
        (80, 100),
        "This purchase represents {affordability_ratio:.0%} of your monthly free "
        "cash flow — very affordable.",
    ),
    (
        (50, 79),
        "At {affordability_ratio:.0%} of your monthly free cash flow, this is a "
        "moderate expense. You can likely absorb it within a month or two.",
    ),
    (
        (20, 49),
        "This costs {months_of_fcf:.1f} months of free cash flow. Consider saving "
        "specifically for it before purchasing.",
    ),
    (
        (0, 19),
        "At {months_of_fcf:.1f} months of free cash flow, this purchase would "
        "significantly strain your finances.",
    ),
]

SAVINGS_HEALTH_TEMPLATES: list[tuple[tuple[int, int], str]] = [
    (
        (80, 100),
        "Your savings rate of {savings_rate:.1%} is excellent. This purchase "
        "won't derail your savings trajectory.",
    ),
    (
        (50, 79),
        "Your savings rate of {savings_rate:.1%} is decent, but this purchase "
        "may temporarily slow your progress toward savings goals.",
    ),
    (
        (20, 49),
        "Your savings rate of {savings_rate:.1%} is below the recommended 20%. "
        "Prioritize building savings before discretionary purchases.",
    ),
    (
        (0, 19),
        "Your savings rate of {savings_rate:.1%} is critically low. Focus on "
        "increasing savings before making non-essential purchases.",
    ),
]

EMERGENCY_BUFFER_TEMPLATES: list[tuple[tuple[int, int], str]] = [
    (
        (80, 100),
        "Your emergency fund covers {buffer_months:.1f} months of essential "
        "expenses — a healthy buffer.",
    ),
    (
        (50, 79),
        "Your emergency fund covers {buffer_months:.1f} months. While adequate, "
        "consider building it to 6 months before large purchases.",
    ),
    (
        (20, 49),
        "Your emergency fund covers only {buffer_months:.1f} months of essential "
        "expenses. Building this buffer should take priority.",
    ),
    (
        (0, 19),
        "Your emergency fund covers less than {buffer_months:.1f} month of "
        "expenses. This is critically low — avoid non-essential spending.",
    ),
]

PRICE_TREND_TEMPLATES: list[tuple[tuple[int, int], str]] = [
    (
        (70, 100),
        "The price is trending upward ({trend_magnitude_pct:+.2f}%/week). "
        "Waiting could mean paying more — consider buying sooner.",
    ),
    (
        (45, 69),
        "The price has been relatively stable ({trend_magnitude_pct:+.2f}%/week). "
        "No urgency from a pricing perspective.",
    ),
    (
        (0, 44),
        "The price is trending downward ({trend_magnitude_pct:+.2f}%/week). "
        "Waiting could save you money.",
    ),
]

PRIORITY_TEMPLATES: list[tuple[tuple[int, int], str]] = [
    (
        (80, 100),
        "You've rated this as a high-priority, {urgency}-urgency purchase. "
        "It aligns well with your stated needs.",
    ),
    (
        (50, 79),
        "This is a moderate-priority purchase with {urgency} urgency. "
        "It's a reasonable want, but not an immediate need.",
    ),
    (
        (20, 49),
        "This is a lower-priority purchase. Consider whether it aligns with "
        "your current financial goals.",
    ),
    (
        (0, 19),
        "This purchase ranks low in your priorities. Consider deferring it "
        "in favor of higher-priority goals.",
    ),
]

DISCRETIONARY_TEMPLATES: list[tuple[tuple[int, int], str]] = [
    (
        (70, 100),
        "Your discretionary spending is well-controlled at "
        "{discretionary_ratio:.0%} of income. This purchase fits comfortably "
        "within your spending patterns.",
    ),
    (
        (40, 69),
        "Your discretionary spending is moderate at {discretionary_ratio:.0%} "
        "of income. This item represents "
        "{item_as_pct_of_discretionary:.0%} of your typical discretionary budget.",
    ),
    (
        (0, 39),
        "Your discretionary spending is high at {discretionary_ratio:.0%} of "
        "income. Adding this purchase would further stretch your budget.",
    ),
]

TIMING_TEMPLATES: list[tuple[tuple[int, int], str]] = [
    (
        (65, 100),
        "Your cash flow trend is positive and there are no major financial "
        "pressures in the near term — good timing for a purchase.",
    ),
    (
        (35, 64),
        "Timing is neutral. No strong signals to buy now or wait.",
    ),
    (
        (0, 34),
        "Timing is unfavorable — your cash flow is declining or you have "
        "upcoming financial commitments. Consider waiting.",
    ),
]

_FACTOR_TEMPLATE_MAP: dict[str, list[tuple[tuple[int, int], str]]] = {
    "affordability": AFFORDABILITY_TEMPLATES,
    "savings_health": SAVINGS_HEALTH_TEMPLATES,
    "emergency_buffer": EMERGENCY_BUFFER_TEMPLATES,
    "price_trend": PRICE_TREND_TEMPLATES,
    "priority": PRIORITY_TEMPLATES,
    "discretionary": DISCRETIONARY_TEMPLATES,
    "timing": TIMING_TEMPLATES,
}

# ---------------------------------------------------------------------------
# Summary templates keyed by verdict
# ---------------------------------------------------------------------------

SUMMARY_TEMPLATES: dict[str, str] = {
    "buy_now": (
        "This looks like a great purchase for you right now. Your finances "
        "are well-positioned, and the timing is favorable."
    ),
    "reasonable": (
        "This is a reasonable purchase. Your financial situation can support "
        "it, though you should be mindful of your other goals."
    ),
    "wait": (
        "Consider waiting on this purchase. While it's not out of reach, "
        "your current financial position suggests patience would pay off."
    ),
    "save_longer": (
        "We recommend saving longer before this purchase. Your current "
        "financial buffers aren't strong enough to absorb this comfortably."
    ),
    "avoid": (
        "This purchase is not advisable right now. Your financial health "
        "indicators suggest focusing on stability before discretionary spending."
    ),
}

# ---------------------------------------------------------------------------
# Suggestion templates keyed by (factor, score_band)
# ---------------------------------------------------------------------------

SUGGESTION_TEMPLATES: dict[str, list[tuple[tuple[int, int], str]]] = {
    "affordability": [
        (
            (0, 49),
            "Set up a dedicated savings pot for this item and contribute "
            "a fixed amount monthly until you can afford it comfortably.",
        ),
        (
            (0, 30),
            "Consider a less expensive alternative that achieves the same "
            "purpose within your budget.",
        ),
    ],
    "savings_health": [
        (
            (0, 49),
            "Try to increase your savings rate to at least 20% of income "
            "before making discretionary purchases.",
        ),
        (
            (0, 30),
            "Review your fixed expenses for potential cuts — even small "
            "reductions compound over time.",
        ),
    ],
    "emergency_buffer": [
        (
            (0, 49),
            "Prioritize building your emergency fund to at least 3 months "
            "of essential expenses.",
        ),
        (
            (0, 20),
            "Consider automating a monthly transfer to your emergency fund "
            "before allocating money to purchases.",
        ),
    ],
    "price_trend": [
        (
            (0, 44),
            "Price is falling — set a price alert and wait for a better deal.",
        ),
        (
            (70, 100),
            "Price is rising — if you've decided to buy, sooner is better "
            "than later from a pricing standpoint.",
        ),
    ],
    "priority": [
        (
            (0, 49),
            "Revisit whether this purchase truly aligns with your current "
            "priorities and needs.",
        ),
    ],
    "discretionary": [
        (
            (0, 39),
            "Track your discretionary spending for a month to identify areas "
            "where you can cut back.",
        ),
    ],
    "timing": [
        (
            (0, 34),
            "Your cash flow is under pressure right now. Wait until your "
            "financial situation stabilizes.",
        ),
    ],
}


def _select_template(
    templates: list[tuple[tuple[int, int], str]],
    score: int,
) -> str | None:
    """Select the appropriate template for a given score.

    Args:
        templates: List of ((low, high), template) tuples.
        score: The factor score to match.

    Returns:
        The matching template string, or None if no match.
    """
    for (low, high), template in templates:
        if low <= score <= high:
            return template
    return None


def _format_template(template: str, metrics: dict[str, Any]) -> str:
    """Safely format a template with metrics, handling missing keys gracefully.

    Args:
        template: A format string.
        metrics: Dict of values to interpolate.

    Returns:
        The formatted string, or the raw template if formatting fails.
    """
    try:
        return template.format(**metrics)
    except (KeyError, ValueError, IndexError):
        return template


def _generate_factor_explanations(
    factor_scores: dict[str, int],
    raw_metrics: dict[str, dict[str, Any]],
) -> dict[str, str]:
    """Generate per-factor explanation strings.

    Args:
        factor_scores: Dict of factor_name -> score.
        raw_metrics: Dict of factor_name -> metrics dict.

    Returns:
        Dict of factor_name -> explanation string.
    """
    explanations: dict[str, str] = {}

    for factor_name, score in factor_scores.items():
        templates = _FACTOR_TEMPLATE_MAP.get(factor_name, [])
        template = _select_template(templates, score)
        metrics = raw_metrics.get(factor_name, {})

        if template is not None:
            explanations[factor_name] = _format_template(template, metrics)
        else:
            explanations[factor_name] = (
                f"{factor_name.replace('_', ' ').title()} score: {score}/100."
            )

    return explanations


def _generate_suggestions(
    factor_scores: dict[str, int],
) -> list[str]:
    """Generate actionable suggestions based on factor scores.

    Args:
        factor_scores: Dict of factor_name -> score.

    Returns:
        A list of unique suggestion strings.
    """
    suggestions: list[str] = []
    seen: set[str] = set()

    for factor_name, score in factor_scores.items():
        templates = SUGGESTION_TEMPLATES.get(factor_name, [])
        for (low, high), suggestion in templates:
            if low <= score <= high and suggestion not in seen:
                suggestions.append(suggestion)
                seen.add(suggestion)

    return suggestions


def generate_explanation(
    factor_scores: dict[str, int],
    raw_metrics: dict[str, dict[str, Any]],
    verdict: str,
    constraint_warnings: list[str],
) -> RecommendationOutput:
    """Generate a complete human-readable recommendation from analytics data.

    Combines per-factor explanations, a verdict-based summary, constraint
    warnings, and actionable suggestions into a single output object.

    Args:
        factor_scores: Dict of factor_name -> score (0-100).
        raw_metrics: Dict of factor_name -> raw metrics dict.
        verdict: Verdict string from score_to_verdict().
        constraint_warnings: List of triggered constraint reason strings.

    Returns:
        A fully populated RecommendationOutput.
    """
    # Compute the final display score (average of factor scores for display)
    total_score = sum(factor_scores.values())
    avg_score = int(round(total_score / len(factor_scores))) if factor_scores else 50

    # Generate per-factor explanations
    factor_explanations = _generate_factor_explanations(factor_scores, raw_metrics)

    # Generate summary from verdict
    summary = SUMMARY_TEMPLATES.get(
        verdict,
        "Review your financial situation before making this purchase.",
    )

    # Generate suggestions
    suggestions = _generate_suggestions(factor_scores)

    # Combine constraint warnings with any other warnings
    warnings = list(constraint_warnings)

    # Flatten raw_metrics for the output
    flat_metrics: dict[str, Any] = {}
    for factor_name, metrics in raw_metrics.items():
        for key, value in metrics.items():
            flat_metrics[f"{factor_name}.{key}"] = value

    return RecommendationOutput(
        score=avg_score,
        verdict=verdict,
        summary=summary,
        factor_scores=factor_scores,
        factor_explanations=factor_explanations,
        warnings=warnings,
        suggestions=suggestions,
        raw_metrics=flat_metrics,
    )
