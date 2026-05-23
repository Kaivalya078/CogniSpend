"""Price normalization utilities.

Phase 1: identity function. Future phases will support multi-currency
conversion and unit-price normalization.
"""

from decimal import Decimal


def normalize_price(price: Decimal, currency: str = "INR") -> Decimal:
    """Normalize price for comparison.

    Phase 1 implementation returns the price as-is. Future versions will
    handle currency conversion, inflation adjustment, and unit-price
    normalization.

    Args:
        price: The raw price value.
        currency: ISO 4217 currency code (default: INR).

    Returns:
        The normalized price (currently identical to input).
    """
    # Future: apply exchange-rate conversion, inflation adjustment, etc.
    _ = currency  # acknowledged but unused in Phase 1
    return price
