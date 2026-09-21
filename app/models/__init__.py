"""
CogniSpend domain models package.

Importing this module registers every SQLAlchemy model with ``Base.metadata``
so that Alembic auto-generation and ``Base.metadata.create_all()`` work
out of the box.
"""

from app.models.alert import Alert
from app.models.financial_profile import FinancialProfile
from app.models.price_snapshot import PriceSnapshot
from app.models.purchase_item import PurchaseItem
from app.models.recommendation import Recommendation, RecommendationExplanation
from app.models.recurring_commitment import RecurringCommitment
from app.models.savings_goal import SavingsGoal
from app.models.user import User

__all__ = [
    "Alert",
    "User",
    "FinancialProfile",
    "RecurringCommitment",
    "SavingsGoal",
    "PurchaseItem",
    "PriceSnapshot",
    "Recommendation",
    "RecommendationExplanation",
]
