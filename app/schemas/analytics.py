from pydantic import BaseModel, Field
from uuid import UUID
from typing import List, Optional


class AffordabilityItemResponse(BaseModel):
    purchase_id: UUID
    purchase_name: str
    current_price: float
    target_price: float
    affordability_ratio: float
    monthly_free_cash_flow: float
    month_equivalent: float
    status: str


class AffordabilitySummaryResponse(BaseModel):
    user_id: UUID
    items: List[AffordabilityItemResponse]
    total_items: int


class SpendingSummaryResponse(BaseModel):
    user_id: UUID
    monthly_income: float
    fixed_expenses: float
    recurring_commitments_total: float
    monthly_free_cash_flow: float
    discretionary_spending_avg: float
    monthly_savings_rate: float
    emergency_buffer_months: float
    cashflow_variance: float
    summary_label: str


class PriceTrendResponse(BaseModel):
    user_id: UUID
    purchase_id: UUID
    purchase_name: str
    current_price: float
    avg_30d_price: Optional[float] = None
    avg_90d_price: Optional[float] = None
    trend_direction: str
    trend_strength: float = Field(ge=0.0, le=100.0)
    snapshot_count: int
    price_range_low: Optional[float] = None
    price_range_high: Optional[float] = None