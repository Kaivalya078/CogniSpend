"""
Slice 4 — Decision Flow Tests.

Validates:
  1. Happy-path single-call creates purchase item + snapshot + recommendation.
  2. Auth enforcement (401, 403).
  3. Missing financial profile returns 422.
  4. Input validation rejects invalid data.
  5. Response contains expected fields and structure.
"""

import uuid
from datetime import date
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, StaticPool
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.dependencies import get_db
from app.main import create_app
from app.models.financial_profile import FinancialProfile
from app.models.user import User
from app.services.auth import create_access_token, hash_password

# ---------------------------------------------------------------------------
# In-memory SQLite test database
# ---------------------------------------------------------------------------

SQLITE_URL = "sqlite://"

engine = create_engine(
    SQLITE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestSession = sessionmaker(bind=engine, autocommit=False, autoflush=False)


def override_get_db():
    db = TestSession()
    try:
        yield db
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(autouse=True)
def setup_db():
    """Create all tables before each test and drop after."""
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client():
    app = create_app()
    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app)


@pytest.fixture()
def user_a():
    """Create and return user A in the test database."""
    db = TestSession()
    user = User(
        id=uuid.uuid4(),
        email="alice@decision-test.com",
        display_name="Alice",
        currency="USD",
        password_hash=hash_password("password123"),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    db.close()
    return user


@pytest.fixture()
def user_b():
    """Create and return user B in the test database."""
    db = TestSession()
    user = User(
        id=uuid.uuid4(),
        email="bob@decision-test.com",
        display_name="Bob",
        currency="USD",
        password_hash=hash_password("password456"),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    db.close()
    return user


@pytest.fixture()
def user_a_with_profile(user_a):
    """Create user A with a healthy financial profile (needed for recommendations)."""
    db = TestSession()
    profile = FinancialProfile(
        user_id=user_a.id,
        monthly_income=Decimal("10000.00"),
        fixed_expenses=Decimal("3000.00"),
        recurring_commitments_total=Decimal("500.00"),
        monthly_free_cash_flow=Decimal("6500.00"),
        discretionary_spending_avg=Decimal("500.00"),
        emergency_fund_balance=Decimal("50000.00"),
        emergency_buffer_months=Decimal("14.29"),
        monthly_savings_target=Decimal("2000.00"),
        monthly_savings_actual=Decimal("2000.00"),
        monthly_savings_rate=Decimal("0.20"),
        is_current=True,
        effective_date=date.today(),
    )
    db.add(profile)
    db.commit()
    db.close()
    return user_a


def auth_header(user_id: uuid.UUID) -> dict:
    """Build an Authorization header with a valid access token for user_id."""
    token = create_access_token(user_id)
    return {"Authorization": f"Bearer {token}"}


VALID_DECISION_PAYLOAD = {
    "name": "MacBook Pro M5",
    "category": "electronics",
    "price": "2499.00",
    "url": "https://apple.com/macbook-pro",
    "user_priority": 4,
    "urgency": "medium",
}


# ===================================================================
# 1. HAPPY PATH
# ===================================================================


class TestDecisionFlowHappyPath:
    """Verify the single-call decision flow works end-to-end."""

    def test_single_call_creates_item_and_recommendation(
        self, client, user_a_with_profile
    ):
        """POST /decide/ creates purchase item + recommendation in one call."""
        user = user_a_with_profile
        resp = client.post(
            f"/api/v1/users/{user.id}/decide/",
            headers=auth_header(user.id),
            json=VALID_DECISION_PAYLOAD,
        )
        assert resp.status_code == 201
        data = resp.json()

        # Verify purchase item was created
        assert "purchase_item" in data
        item = data["purchase_item"]
        assert item["name"] == "MacBook Pro M5"
        assert item["category"] == "electronics"
        assert item["user_id"] == str(user.id)
        assert item["is_active"] is True

        # Verify recommendation was generated
        assert "recommendation" in data
        rec = data["recommendation"]
        assert rec["user_id"] == str(user.id)
        assert rec["purchase_item_id"] == item["id"]
        assert "verdict" in rec
        assert "score" in rec
        assert rec["score"] >= 0

        # Verify alerts array exists (may be empty for healthy finances)
        assert "alerts" in data
        assert isinstance(data["alerts"], list)

    def test_decision_response_includes_recommendation_details(
        self, client, user_a_with_profile
    ):
        """The recommendation should include full detail fields."""
        user = user_a_with_profile
        resp = client.post(
            f"/api/v1/users/{user.id}/decide/",
            headers=auth_header(user.id),
            json=VALID_DECISION_PAYLOAD,
        )
        assert resp.status_code == 201
        rec = resp.json()["recommendation"]

        # Check key recommendation fields are present
        assert "summary" in rec
        assert "factor_scores" in rec
        assert "warnings" in rec
        assert "suggestions" in rec
        assert "verdict" in rec
        assert rec["verdict"] in (
            "buy_now", "reasonable", "wait", "save_longer", "avoid"
        )

    def test_decision_with_minimal_payload(self, client, user_a_with_profile):
        """Minimal payload (name, category, price) should work with defaults."""
        user = user_a_with_profile
        resp = client.post(
            f"/api/v1/users/{user.id}/decide/",
            headers=auth_header(user.id),
            json={
                "name": "USB Cable",
                "category": "electronics",
                "price": "15.99",
            },
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["purchase_item"]["name"] == "USB Cable"
        assert data["purchase_item"]["urgency"] == "medium"  # default
        assert data["purchase_item"]["user_priority"] == 3  # default


# ===================================================================
# 2. AUTH ENFORCEMENT
# ===================================================================


class TestDecisionFlowAuth:
    """Decision endpoint enforces auth and ownership."""

    def test_no_token_returns_401(self, client, user_a):
        resp = client.post(
            f"/api/v1/users/{user_a.id}/decide/",
            json=VALID_DECISION_PAYLOAD,
        )
        assert resp.status_code == 401

    def test_wrong_user_returns_403(self, client, user_a, user_b):
        resp = client.post(
            f"/api/v1/users/{user_a.id}/decide/",
            headers=auth_header(user_b.id),
            json=VALID_DECISION_PAYLOAD,
        )
        assert resp.status_code == 403


# ===================================================================
# 3. ERROR CASES
# ===================================================================


class TestDecisionFlowErrors:
    """Decision endpoint handles error cases properly."""

    def test_no_financial_profile_returns_422(self, client, user_a):
        """Without a financial profile, the recommendation engine can't run."""
        resp = client.post(
            f"/api/v1/users/{user_a.id}/decide/",
            headers=auth_header(user_a.id),
            json=VALID_DECISION_PAYLOAD,
        )
        assert resp.status_code == 422
        assert "financial profile" in resp.json()["detail"].lower()

    def test_invalid_category_returns_422(self, client, user_a_with_profile):
        """Invalid category should be rejected by Pydantic validation."""
        user = user_a_with_profile
        resp = client.post(
            f"/api/v1/users/{user.id}/decide/",
            headers=auth_header(user.id),
            json={
                "name": "Invalid Item",
                "category": "invalid_category",
                "price": "100.00",
            },
        )
        assert resp.status_code == 422

    def test_negative_price_returns_422(self, client, user_a_with_profile):
        """Negative price should be rejected."""
        user = user_a_with_profile
        resp = client.post(
            f"/api/v1/users/{user.id}/decide/",
            headers=auth_header(user.id),
            json={
                "name": "Bad Item",
                "category": "electronics",
                "price": "-50.00",
            },
        )
        assert resp.status_code == 422

    def test_empty_name_returns_422(self, client, user_a_with_profile):
        """Empty name should be rejected."""
        user = user_a_with_profile
        resp = client.post(
            f"/api/v1/users/{user.id}/decide/",
            headers=auth_header(user.id),
            json={
                "name": "  ",
                "category": "electronics",
                "price": "100.00",
            },
        )
        assert resp.status_code == 422

    def test_invalid_urgency_returns_422(self, client, user_a_with_profile):
        """Invalid urgency value should be rejected."""
        user = user_a_with_profile
        resp = client.post(
            f"/api/v1/users/{user.id}/decide/",
            headers=auth_header(user.id),
            json={
                "name": "Bad Urgency Item",
                "category": "electronics",
                "price": "100.00",
                "urgency": "ultra_high",
            },
        )
        assert resp.status_code == 422

    def test_priority_out_of_range_returns_422(self, client, user_a_with_profile):
        """Priority outside 1-5 should be rejected."""
        user = user_a_with_profile
        resp = client.post(
            f"/api/v1/users/{user.id}/decide/",
            headers=auth_header(user.id),
            json={
                "name": "Bad Priority Item",
                "category": "electronics",
                "price": "100.00",
                "user_priority": 10,
            },
        )
        assert resp.status_code == 422
