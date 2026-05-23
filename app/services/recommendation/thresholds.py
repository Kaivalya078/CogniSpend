"""Score-to-verdict thresholds and display labels.

Defines the mapping from a 0-100 numeric score to a human-readable
verdict string and its display label.
"""

SCORING_MODEL_VERSION: str = "v1.0.0"

VERDICT_THRESHOLDS: list[tuple[int, str]] = [
    (85, "buy_now"),
    (65, "reasonable"),
    (45, "wait"),
    (25, "save_longer"),
    (0, "avoid"),
]


def score_to_verdict(score: int) -> str:
    """Map a 0-100 score to a verdict string.

    Iterates through VERDICT_THRESHOLDS (highest first) and returns the
    verdict whose threshold the score meets or exceeds.

    Args:
        score: An integer score in [0, 100].

    Returns:
        A verdict string such as 'buy_now', 'reasonable', 'wait',
        'save_longer', or 'avoid'.
    """
    for threshold, verdict in VERDICT_THRESHOLDS:
        if score >= threshold:
            return verdict
    return "avoid"


VERDICT_LABELS: dict[str, str] = {
    "buy_now": "Buy Now",
    "reasonable": "Reasonable Purchase",
    "wait": "Wait",
    "save_longer": "Save Longer",
    "avoid": "Avoid",
}
