"""Pydantic v2 schemas for the CogniSpend API."""

from app.schemas.alert import AlertCreate, AlertResponse, AlertUpdate
from app.schemas.decision import DecisionRequest, DecisionResponse

from app.schemas.auth import (

    LoginRequest,
    RegisterRequest,
    SetPasswordRequest,
    TokenRefreshRequest,
    TokenResponse,
)
from app.schemas.analytics import (
    AffordabilityItemResponse,
    AffordabilitySummaryResponse,
    PriceTrendResponse,
    SpendingSummaryResponse,
)
from app.schemas.financial_profile import FinancialProfileCreate, FinancialProfileResponse
from app.schemas.price_snapshot import PriceSnapshotCreate, PriceSnapshotResponse
from app.schemas.purchase_item import (
    PurchaseItemCreate,
    PurchaseItemResponse,
    PurchaseItemUpdate,
)
from app.schemas.recommendation import (
    RecommendationResponse,
    RecommendationSummary,
    SandboxRequest,
    SandboxResponse,
    ScoringFactorWeights,
)
from app.schemas.recurring_commitment import (
    RecurringCommitmentCreate,
    RecurringCommitmentResponse,
    RecurringCommitmentUpdate,
)
from app.schemas.savings_goal import (
    SavingsGoalCreate,
    SavingsGoalResponse,
    SavingsGoalUpdate,
)
from app.schemas.user import UserCreate, UserResponse, UserUpdate

__all__ = [
    # Alert
    "AlertCreate",
    "AlertUpdate",
    "AlertResponse",
    # Decision
    "DecisionRequest",
    "DecisionResponse",
    # Auth
    "RegisterRequest",
    "LoginRequest",
    "TokenResponse",
    "TokenRefreshRequest",
    "SetPasswordRequest",
    # User
    "UserCreate",
    "UserUpdate",
    "UserResponse",
    # FinancialProfile
    "FinancialProfileCreate",
    "FinancialProfileResponse",
    # RecurringCommitment
    "RecurringCommitmentCreate",
    "RecurringCommitmentUpdate",
    "RecurringCommitmentResponse",
    # SavingsGoal
    "SavingsGoalCreate",
    "SavingsGoalUpdate",
    "SavingsGoalResponse",
    # PurchaseItem
    "PurchaseItemCreate",
    "PurchaseItemUpdate",
    "PurchaseItemResponse",
    # PriceSnapshot
    "PriceSnapshotCreate",
    "PriceSnapshotResponse",
    # Recommendation
    "RecommendationResponse",
    "RecommendationSummary",
    "ScoringFactorWeights",
    "SandboxRequest",
    "SandboxResponse",
    # Analytics
    "AffordabilityItemResponse",
    "AffordabilitySummaryResponse",
    "SpendingSummaryResponse",
    "PriceTrendResponse",
]
