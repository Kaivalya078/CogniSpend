"""Sandbox endpoint for weight-calibration and scoring experimentation.

Runs the scoring pipeline against synthetic data supplied in the request
body.  Nothing is persisted — this is a pure computation endpoint used
during model tuning and integration testing.
"""

from fastapi import APIRouter, status

from app.schemas.recommendation import SandboxRequest, SandboxResponse
from app.services.recommendation.scoring import DEFAULT_WEIGHTS, compute_weighted_score
from app.services.recommendation.constraints import apply_constraints
from app.services.recommendation.explanations import generate_explanation
from app.services.recommendation.thresholds import score_to_verdict
from app.services.analytics.affordability import (
    compute_affordability,
    compute_emergency_buffer,
)
from app.services.analytics.spending_patterns import (
    compute_savings_health,
    compute_discretionary_score,
    compute_priority_score,
)
from app.services.analytics.types import AnalyticsResult, FactorResult

router = APIRouter(prefix="/sandbox", tags=["Sandbox"])


@router.post(
    "/score",
    response_model=SandboxResponse,
    status_code=status.HTTP_200_OK,
)
def sandbox_score(payload: SandboxRequest) -> SandboxResponse:
    """Run the scoring pipeline without any database interaction.

    Accepts a fully self-contained request with synthetic financial data,
    constructs the analytics intermediaries in-memory, and returns the
    scored result for inspection and weight calibration.
    """
    weights_input = payload.weights
    active_weights = (
        {
            "affordability": weights_input.affordability,
            "savings_health": weights_input.savings_health,
            "emergency_buffer": weights_input.emergency_buffer,
            "price_trend": weights_input.price_trend,
            "priority": weights_input.priority,
            "discretionary": weights_input.discretionary,
            "timing": weights_input.timing,
        }
        if weights_input is not None
        else DEFAULT_WEIGHTS
    )

    # --- Run analytics in-memory (no DB) ---
    affordability = compute_affordability(
        item_price=payload.item_price,
        monthly_free_cash_flow=(
            payload.monthly_income
            - payload.fixed_expenses
            - payload.recurring_commitments_total
        ),
    )
    emergency_buffer = compute_emergency_buffer(
        emergency_fund_balance=payload.emergency_fund_balance,
        fixed_expenses=payload.fixed_expenses,
        recurring_total=payload.recurring_commitments_total,
    )
    savings_health = compute_savings_health(
        monthly_savings_actual=payload.monthly_savings_actual,
        monthly_income=payload.monthly_income,
        savings_goals=[],
    )
    # Price trend: use a neutral FactorResult when no snapshots available
    price_trend = FactorResult(
        score=50,
        raw_metrics={
            "trend_direction": payload.price_trend_direction,
            "trend_magnitude_pct": 0.0,
            "snapshot_count": 0,
            "price_min": float(payload.item_price),
            "price_max": float(payload.item_price),
            "has_sufficient_data": False,
        },
        factor_name="price_trend",
    )
    priority = compute_priority_score(
        user_priority=payload.user_priority,
        urgency=payload.urgency,
        savings_goals=[],
    )
    discretionary = compute_discretionary_score(
        discretionary_spending_avg=payload.discretionary_spending_avg,
        monthly_income=payload.monthly_income,
        item_price=payload.item_price,
    )
    # Timing: neutral when no history supplied
    timing = FactorResult(
        score=50,
        raw_metrics={"base_score": 50.0, "adjustments": {}, "total_adjustment": 0.0},
        factor_name="timing",
    )

    analytics = AnalyticsResult(
        affordability=affordability,
        savings_health=savings_health,
        emergency_buffer=emergency_buffer,
        price_trend=price_trend,
        priority=priority,
        discretionary=discretionary,
        timing=timing,
    )

    factor_scores = analytics.to_factor_scores()
    raw_weighted = compute_weighted_score(factor_scores, active_weights)

    # Constraint context
    fcf = float(
        payload.monthly_income
        - payload.fixed_expenses
        - payload.recurring_commitments_total
    )
    constraint_ctx = {
        "affordability_ratio": affordability.raw_metrics.get("affordability_ratio", 0),
        "buffer_months": emergency_buffer.raw_metrics.get("buffer_months", 999),
        "savings_rate": savings_health.raw_metrics.get("savings_rate", 0),
        "has_earmarked_savings": False,
        "item_price": float(payload.item_price),
        "monthly_free_cash_flow": fcf,
    }
    final_score, constraint_warnings = apply_constraints(raw_weighted, constraint_ctx)
    verdict = score_to_verdict(final_score)

    raw_metrics = analytics.to_raw_metrics()
    output = generate_explanation(
        factor_scores=factor_scores,
        raw_metrics=raw_metrics,
        verdict=verdict,
        constraint_warnings=constraint_warnings,
    )
    output.score = final_score
    output.verdict = verdict

    return SandboxResponse(
        score=final_score,
        verdict=verdict,
        factor_scores={k: float(v) for k, v in factor_scores.items()},
        factor_explanations=output.factor_explanations,
        warnings=output.warnings,
        suggestions=output.suggestions,
        weights_used=active_weights,
    )
