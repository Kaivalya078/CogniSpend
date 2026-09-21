"""Recommendation orchestrator — single entry point for generating recommendations.

Coordinates the analytics layer, scoring engine, constraint system, and
explanation generator to produce a complete purchase recommendation.
"""

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.financial_profile import FinancialProfile
from app.models.price_snapshot import PriceSnapshot
from app.models.purchase_item import PurchaseItem
from app.models.recommendation import Recommendation
from app.models.recurring_commitment import RecurringCommitment
from app.models.savings_goal import SavingsGoal
from app.services.analytics.affordability import (
    compute_affordability,
    compute_emergency_buffer,
)
from app.services.analytics.cashflow_volatility import compute_timing_score
from app.services.analytics.spending_patterns import (
    compute_discretionary_score,
    compute_priority_score,
    compute_savings_health,
)
from app.services.analytics.types import AnalyticsResult
from app.services.pricing.trend_analysis import compute_price_trend
from app.services.recommendation.constraints import apply_constraints
from app.services.recommendation.explanations import (
    RecommendationOutput,
    generate_explanation,
)
from app.services.recommendation.scoring import compute_weighted_score
from app.services.recommendation.thresholds import (
    SCORING_MODEL_VERSION,
    score_to_verdict,
)

# Idempotency window: skip regeneration if a recommendation exists
# for the same (purchase_item_id, financial_profile_id) within this window.
_IDEMPOTENCY_WINDOW_SECONDS: int = 60


def generate_recommendation(
    db: Session,
    user_id: UUID,
    purchase_item_id: UUID,
    custom_weights: dict[str, float] | None = None,
) -> RecommendationOutput:
    """Single entry point for generating a purchase recommendation.

    Steps:
        1. Load current financial profile (raise if none).
        2. Load purchase item + price history (raise if not found).
        3. Load active savings goals and recurring commitments.
        4. Check idempotency — return existing if within window.
        5. Run analytics layer to produce AnalyticsResult.
        6. Run scoring engine (weighted score + constraints).
        7. Generate explanation.
        8. Persist recommendation + explanation to DB.
        9. Return RecommendationOutput.

    Args:
        db: SQLAlchemy database session.
        user_id: The user requesting the recommendation.
        purchase_item_id: The purchase item to evaluate.
        custom_weights: Optional custom factor weights.

    Returns:
        A RecommendationOutput with scores, verdict, and explanations.

    Raises:
        ValueError: If the user has no financial profile or the item is not found.
    """
    # 1. Load current financial profile
    financial_profile = db.scalars(
        select(FinancialProfile)
        .where(FinancialProfile.user_id == user_id)
        .where(FinancialProfile.is_current.is_(True))
        .order_by(FinancialProfile.created_at.desc())
        .limit(1)
    ).first()

    if financial_profile is None:
        raise ValueError(
            "No financial profile found. Create a financial profile before "
            "requesting recommendations."
        )

    # 2. Load purchase item + price history
    purchase_item = db.get(PurchaseItem, purchase_item_id)
    if purchase_item is None:
        raise ValueError(f"Purchase item {purchase_item_id} not found")

    price_snapshots = list(
        db.scalars(
            select(PriceSnapshot)
            .where(PriceSnapshot.purchase_item_id == purchase_item_id)
            .order_by(PriceSnapshot.observed_date.asc())
        ).all()
    )

    # 3. Load active savings goals and recurring commitments
    savings_goals = list(
        db.scalars(
            select(SavingsGoal)
            .where(SavingsGoal.user_id == user_id)
            .where(SavingsGoal.is_active.is_(True))
        ).all()
    )

    recurring_commitments = list(
        db.scalars(
            select(RecurringCommitment)
            .where(RecurringCommitment.user_id == user_id)
            .where(RecurringCommitment.is_active.is_(True))
        ).all()
    )

    # 4. Idempotency check
    cutoff = datetime.now(timezone.utc) - timedelta(
        seconds=_IDEMPOTENCY_WINDOW_SECONDS
    )
    existing = db.scalars(
        select(Recommendation)
        .where(Recommendation.purchase_item_id == purchase_item_id)
        .where(Recommendation.financial_profile_id == financial_profile.id)
        .where(Recommendation.created_at >= cutoff)
        .order_by(Recommendation.created_at.desc())
        .limit(1)
    ).first()

    if existing is not None:
        return RecommendationOutput(
            score=existing.score,
            verdict=existing.verdict,
            summary=existing.summary,
            factor_scores=existing.factor_scores or {},
            factor_explanations=existing.factor_explanations or {},
            warnings=existing.warnings or [],
            suggestions=existing.suggestions or [],
            raw_metrics=existing.raw_metrics or {},
        )

    # Load profile history for timing analysis
    financial_profiles_history = list(
        db.scalars(
            select(FinancialProfile)
            .where(FinancialProfile.user_id == user_id)
            .order_by(FinancialProfile.created_at.desc())
            .limit(12)
        ).all()
    )

    # 5. Run analytics
    analytics_result = _run_analytics(
        financial_profile=financial_profile,
        purchase_item=purchase_item,
        price_snapshots=price_snapshots,
        savings_goals=savings_goals,
        recurring_commitments=recurring_commitments,
        financial_profiles_history=financial_profiles_history,
    )

    # 6. Scoring
    factor_scores = analytics_result.to_factor_scores()
    raw_weighted = compute_weighted_score(factor_scores, custom_weights)

    constraint_context = _build_constraint_context(
        analytics_result, financial_profile, purchase_item
    )
    final_score, constraint_warnings = apply_constraints(
        raw_weighted, constraint_context
    )

    verdict = score_to_verdict(final_score)

    # 7. Generate explanation
    raw_metrics = analytics_result.to_raw_metrics()
    output = generate_explanation(
        factor_scores=factor_scores,
        raw_metrics=raw_metrics,
        verdict=verdict,
        constraint_warnings=constraint_warnings,
    )
    # Override the score with the constraint-adjusted score
    output.score = final_score
    output.verdict = verdict

    # 8. Persist recommendation
    recommendation = Recommendation(
        user_id=user_id,
        purchase_item_id=purchase_item_id,
        financial_profile_id=financial_profile.id,
        score=final_score,
        verdict=verdict,
        summary=output.summary,
        factor_scores=factor_scores,
        factor_explanations=output.factor_explanations,
        warnings=output.warnings,
        suggestions=output.suggestions,
        raw_metrics=output.raw_metrics,
        scoring_model_version=SCORING_MODEL_VERSION,
    )
    db.add(recommendation)
    db.commit()
    db.refresh(recommendation)

    # 9. Check for verdict change vs previous recommendation
    prev_rec = db.scalars(
        select(Recommendation)
        .where(
            Recommendation.purchase_item_id == purchase_item_id,
            Recommendation.id != recommendation.id,
        )
        .order_by(Recommendation.created_at.desc())
        .limit(1)
    ).first()
    if prev_rec is not None and prev_rec.verdict != verdict:
        from app.services.alert import trigger_verdict_change_alert

        trigger_verdict_change_alert(
            db,
            user_id=user_id,
            purchase_item_id=purchase_item_id,
            recommendation_id=recommendation.id,
            item_name=purchase_item.name,
            old_verdict=prev_rec.verdict,
            new_verdict=verdict,
        )

    return output


def _run_analytics(
    financial_profile: FinancialProfile,
    purchase_item: PurchaseItem,
    price_snapshots: list[PriceSnapshot],
    savings_goals: list[SavingsGoal],
    recurring_commitments: list[RecurringCommitment],
    financial_profiles_history: list[FinancialProfile],
) -> AnalyticsResult:
    """Run all analytics computations and return aggregated result.

    Coordinates the individual factor computations from the analytics
    sub-modules.

    Args:
        financial_profile: The user's current financial profile.
        purchase_item: The item being evaluated.
        price_snapshots: Historical price observations for the item.
        savings_goals: Active savings goals.
        recurring_commitments: Active recurring commitments.
        financial_profiles_history: Recent financial profile snapshots.

    Returns:
        An AnalyticsResult aggregating all factor scores.
    """
    item_price = purchase_item.current_best_price or Decimal("0")

    # Affordability
    affordability = compute_affordability(
        item_price=item_price,
        monthly_free_cash_flow=financial_profile.monthly_free_cash_flow,
    )

    # Emergency buffer
    recurring_total = financial_profile.recurring_commitments_total or Decimal("0")
    emergency_buffer = compute_emergency_buffer(
        emergency_fund_balance=financial_profile.emergency_fund_balance,
        fixed_expenses=financial_profile.fixed_expenses,
        recurring_total=recurring_total,
    )

    # Savings health
    savings_health = compute_savings_health(
        monthly_savings_actual=financial_profile.monthly_savings_actual,
        monthly_income=financial_profile.monthly_income,
        savings_goals=savings_goals,
    )

    # Price trend
    price_trend_result = compute_price_trend(price_snapshots)
    from app.services.analytics.types import FactorResult

    price_trend = FactorResult(
        score=price_trend_result.score,
        raw_metrics={
            "trend_direction": price_trend_result.trend_direction,
            "trend_magnitude_pct": price_trend_result.trend_magnitude_pct,
            "snapshot_count": price_trend_result.snapshot_count,
            "price_min": float(price_trend_result.price_range[0]),
            "price_max": float(price_trend_result.price_range[1]),
            "has_sufficient_data": price_trend_result.has_sufficient_data,
        },
        factor_name="price_trend",
    )

    # Priority
    user_priority = getattr(purchase_item, "user_priority", 3)
    urgency = getattr(purchase_item, "urgency", "medium")
    priority = compute_priority_score(
        user_priority=user_priority,
        urgency=urgency,
        savings_goals=savings_goals,
    )

    # Discretionary
    discretionary = compute_discretionary_score(
        discretionary_spending_avg=(
            financial_profile.discretionary_spending_avg or Decimal("0")
        ),
        monthly_income=financial_profile.monthly_income,
        item_price=item_price,
    )

    # Timing
    timing = compute_timing_score(
        financial_profiles=financial_profiles_history,
        savings_goals=savings_goals,
        recurring_commitments=recurring_commitments,
    )

    return AnalyticsResult(
        affordability=affordability,
        savings_health=savings_health,
        emergency_buffer=emergency_buffer,
        price_trend=price_trend,
        priority=priority,
        discretionary=discretionary,
        timing=timing,
    )


def _build_constraint_context(
    analytics_result: AnalyticsResult,
    financial_profile: FinancialProfile,
    purchase_item: PurchaseItem,
) -> dict:
    """Build the context dict consumed by the constraint engine.

    Extracts key metrics from analytics results and financial data into a
    flat dictionary that constraint lambdas can evaluate.

    Args:
        analytics_result: The complete analytics output.
        financial_profile: The user's current financial profile.
        purchase_item: The item being evaluated.

    Returns:
        A dict with keys matching what DEFAULT_CONSTRAINTS expect.
    """
    affordability_metrics = analytics_result.affordability.raw_metrics
    emergency_metrics = analytics_result.emergency_buffer.raw_metrics
    savings_metrics = analytics_result.savings_health.raw_metrics

    # Check if the user has earmarked savings for this specific item
    has_earmarked_savings = getattr(purchase_item, "earmarked_savings", None)
    if has_earmarked_savings is not None:
        has_earmarked = float(has_earmarked_savings) > 0
    else:
        has_earmarked = False

    return {
        "affordability_ratio": affordability_metrics.get("affordability_ratio", 0),
        "buffer_months": emergency_metrics.get("buffer_months", 999),
        "savings_rate": savings_metrics.get("savings_rate", 0),
        "has_earmarked_savings": has_earmarked,
        "item_price": float(
            purchase_item.current_best_price or Decimal("0")
        ),
        "monthly_free_cash_flow": float(
            financial_profile.monthly_free_cash_flow
        ),
    }
