"""Sanity checks for financial profile inputs.

Validates incoming financial data and returns warnings for values that are
technically valid but implausible, helping users catch data-entry mistakes.
"""

from decimal import Decimal


def validate_financial_inputs(
    monthly_income: Decimal,
    fixed_expenses: Decimal,
    emergency_fund_balance: Decimal,
    monthly_savings_actual: Decimal,
    discretionary_spending_avg: Decimal | None = None,
) -> list[str]:
    """Validate and return warnings for implausible financial data.

    Args:
        monthly_income: Gross monthly income.
        fixed_expenses: Total fixed monthly expenses (rent, EMIs, etc.).
        emergency_fund_balance: Current emergency fund balance.
        monthly_savings_actual: Actual monthly savings amount.
        discretionary_spending_avg: Average monthly discretionary spending.

    Returns:
        A list of warning strings for implausible (but not invalid) values.

    Raises:
        ValueError: If any input is fundamentally invalid (e.g. negative income).
    """
    warnings: list[str] = []

    # --- Hard errors ---
    if monthly_income <= 0:
        raise ValueError("Monthly income must be positive")

    if fixed_expenses < 0:
        raise ValueError("Fixed expenses cannot be negative")

    if emergency_fund_balance < 0:
        raise ValueError("Emergency fund balance cannot be negative")

    # --- Soft warnings ---
    if fixed_expenses > monthly_income * 2:
        warnings.append(
            "Fixed expenses exceed twice your income — please verify"
        )

    if monthly_savings_actual < 0:
        warnings.append(
            "Negative savings rate detected — you are spending more than earning"
        )

    if monthly_savings_actual > monthly_income:
        warnings.append(
            "Reported savings exceed total income — please verify"
        )

    if discretionary_spending_avg is not None:
        if discretionary_spending_avg < 0:
            warnings.append(
                "Discretionary spending is negative — please verify"
            )
        total_outflow = fixed_expenses + discretionary_spending_avg + monthly_savings_actual
        if total_outflow > monthly_income * Decimal("1.5"):
            warnings.append(
                "Total outflows (fixed + discretionary + savings) exceed 1.5x income — "
                "please verify your figures"
            )

    if emergency_fund_balance > monthly_income * 120:
        warnings.append(
            "Emergency fund exceeds 10 years of income — "
            "is this the correct amount?"
        )

    return warnings
