"""Analytics services — factor scoring for purchase recommendations."""
from app.services.analytics.affordability import compute_affordability, compute_emergency_buffer
from app.services.analytics.spending_patterns import (
    compute_savings_health,
    compute_discretionary_score,
    compute_priority_score,
)
from app.services.analytics.cashflow_volatility import compute_timing_score