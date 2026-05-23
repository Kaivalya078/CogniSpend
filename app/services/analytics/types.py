"""Shared types for the analytics layer.

Defines FactorResult (single factor output) and AnalyticsResult (aggregated
output of all analytics computations consumed by the recommendation engine).
"""

from dataclasses import dataclass, field
from typing import Any


@dataclass
class FactorResult:
    """Result of a single analytics factor computation."""

    score: int  # 0-100 normalized
    raw_metrics: dict[str, Any]  # raw values used for explanation generation
    factor_name: str


@dataclass
class AnalyticsResult:
    """Aggregated result of all analytics computations."""

    affordability: FactorResult
    savings_health: FactorResult
    emergency_buffer: FactorResult
    price_trend: FactorResult
    priority: FactorResult
    discretionary: FactorResult
    timing: FactorResult

    def to_factor_scores(self) -> dict[str, int]:
        """Return a dict mapping factor_name -> score."""
        return {
            self.affordability.factor_name: self.affordability.score,
            self.savings_health.factor_name: self.savings_health.score,
            self.emergency_buffer.factor_name: self.emergency_buffer.score,
            self.price_trend.factor_name: self.price_trend.score,
            self.priority.factor_name: self.priority.score,
            self.discretionary.factor_name: self.discretionary.score,
            self.timing.factor_name: self.timing.score,
        }

    def to_raw_metrics(self) -> dict[str, dict[str, Any]]:
        """Return a dict mapping factor_name -> raw_metrics."""
        return {
            self.affordability.factor_name: self.affordability.raw_metrics,
            self.savings_health.factor_name: self.savings_health.raw_metrics,
            self.emergency_buffer.factor_name: self.emergency_buffer.raw_metrics,
            self.price_trend.factor_name: self.price_trend.raw_metrics,
            self.priority.factor_name: self.priority.raw_metrics,
            self.discretionary.factor_name: self.discretionary.raw_metrics,
            self.timing.factor_name: self.timing.raw_metrics,
        }
