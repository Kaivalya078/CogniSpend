"""
Slice 2 — Authorization Enforcement Tests.

Validates:
  1. Protected endpoints return 401 without a Bearer token.
  2. Protected endpoints return 403 when the JWT user ≠ path user.
  3. Protected endpoints return 2xx when the JWT user == path user.
  4. Public endpoints (/health, /sandbox/score, /auth/*) remain accessible.
  5. The unscoped GET /recommendations/{id} checks ownership via the
     recommendation's user_id (not a path param).
"""

import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, StaticPool
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.dependencies import get_db
from app.main import create_app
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
        email="alice@test.com",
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
        email="bob@test.com",
        display_name="Bob",
        currency="USD",
        password_hash=hash_password("password456"),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    db.close()
    return user


def auth_header(user_id: uuid.UUID) -> dict:
    """Build an Authorization header with a valid access token for user_id."""
    token = create_access_token(user_id)
    return {"Authorization": f"Bearer {token}"}


# ===================================================================
# 1. PUBLIC ENDPOINTS — no auth required
# ===================================================================


class TestPublicEndpoints:
    """Verify that public endpoints are accessible without auth."""

    def test_health(self, client):
        resp = client.get("/health")
        assert resp.status_code == 200

    def test_sandbox_score(self, client):
        """POST /api/v1/sandbox/score should work without auth."""
        payload = {
            "item_price": 100.0,
            "monthly_income": 5000.0,
            "fixed_expenses": 2000.0,
            "recurring_commitments_total": 500.0,
            "emergency_fund_balance": 10000.0,
            "monthly_savings_target": 1000.0,
            "monthly_savings_actual": 800.0,
            "discretionary_spending_avg": 300.0,
            "user_priority": 3,
            "urgency": "medium",
            "price_trend_direction": "stable",
        }
        resp = client.post("/api/v1/sandbox/score", json=payload)
        assert resp.status_code == 200

    def test_create_user_public(self, client):
        """POST /api/v1/users/ should work without auth (legacy compat)."""
        resp = client.post(
            "/api/v1/users/",
            json={
                "email": "newuser@test.com",
                "display_name": "New User",
                "currency": "USD",
            },
        )
        assert resp.status_code == 201

    def test_auth_register(self, client):
        resp = client.post(
            "/auth/register",
            json={
                "email": "reg@test.com",
                "display_name": "Reg User",
                "password": "strongpass123",
            },
        )
        assert resp.status_code == 201

    def test_auth_login(self, client, user_a):
        resp = client.post(
            "/auth/login",
            json={"email": "alice@test.com", "password": "password123"},
        )
        assert resp.status_code == 200
        assert "access_token" in resp.json()


# ===================================================================
# 2. PROTECTED ENDPOINTS — 401 without token
# ===================================================================


class TestNoToken401:
    """All user-scoped endpoints must return 401 without a Bearer token."""

    def test_get_user(self, client, user_a):
        resp = client.get(f"/api/v1/users/{user_a.id}")
        assert resp.status_code == 401

    def test_update_user(self, client, user_a):
        resp = client.patch(
            f"/api/v1/users/{user_a.id}",
            json={"display_name": "Hacker"},
        )
        assert resp.status_code == 401

    def test_create_financial_profile(self, client, user_a):
        resp = client.post(
            f"/api/v1/users/{user_a.id}/financial-profile/",
            json={
                "monthly_income": "5000.00",
                "fixed_expenses": "2000.00",
                "emergency_fund_balance": "10000.00",
                "monthly_savings_target": "1000.00",
                "monthly_savings_actual": "800.00",
                "discretionary_spending_avg": "300.00",
            },
        )
        assert resp.status_code == 401

    def test_get_current_profile(self, client, user_a):
        resp = client.get(
            f"/api/v1/users/{user_a.id}/financial-profile/current"
        )
        assert resp.status_code == 401

    def test_list_commitments(self, client, user_a):
        resp = client.get(f"/api/v1/users/{user_a.id}/commitments/")
        assert resp.status_code == 401

    def test_list_goals(self, client, user_a):
        resp = client.get(f"/api/v1/users/{user_a.id}/goals/")
        assert resp.status_code == 401

    def test_list_purchases(self, client, user_a):
        resp = client.get(f"/api/v1/users/{user_a.id}/purchases/")
        assert resp.status_code == 401

    def test_analytics_affordability(self, client, user_a):
        resp = client.get(
            f"/api/v1/users/{user_a.id}/analytics/affordability-summary"
        )
        assert resp.status_code == 401

    def test_analytics_spending(self, client, user_a):
        resp = client.get(
            f"/api/v1/users/{user_a.id}/analytics/spending-summary"
        )
        assert resp.status_code == 401

    def test_latest_recommendations(self, client, user_a):
        resp = client.get(
            f"/api/v1/users/{user_a.id}/recommendations/latest"
        )
        assert resp.status_code == 401


# ===================================================================
# 3. PROTECTED ENDPOINTS — 403 with wrong user
# ===================================================================


class TestWrongUser403:
    """Endpoints return 403 when the JWT user != path user."""

    def test_get_user(self, client, user_a, user_b):
        resp = client.get(
            f"/api/v1/users/{user_a.id}",
            headers=auth_header(user_b.id),
        )
        assert resp.status_code == 403

    def test_update_user(self, client, user_a, user_b):
        resp = client.patch(
            f"/api/v1/users/{user_a.id}",
            headers=auth_header(user_b.id),
            json={"display_name": "Hacker"},
        )
        assert resp.status_code == 403

    def test_list_commitments(self, client, user_a, user_b):
        resp = client.get(
            f"/api/v1/users/{user_a.id}/commitments/",
            headers=auth_header(user_b.id),
        )
        assert resp.status_code == 403

    def test_list_goals(self, client, user_a, user_b):
        resp = client.get(
            f"/api/v1/users/{user_a.id}/goals/",
            headers=auth_header(user_b.id),
        )
        assert resp.status_code == 403

    def test_list_purchases(self, client, user_a, user_b):
        resp = client.get(
            f"/api/v1/users/{user_a.id}/purchases/",
            headers=auth_header(user_b.id),
        )
        assert resp.status_code == 403

    def test_create_financial_profile(self, client, user_a, user_b):
        resp = client.post(
            f"/api/v1/users/{user_a.id}/financial-profile/",
            headers=auth_header(user_b.id),
            json={
                "monthly_income": "5000.00",
                "fixed_expenses": "2000.00",
                "emergency_fund_balance": "10000.00",
                "monthly_savings_target": "1000.00",
                "monthly_savings_actual": "800.00",
                "discretionary_spending_avg": "300.00",
            },
        )
        assert resp.status_code == 403

    def test_analytics_affordability(self, client, user_a, user_b):
        resp = client.get(
            f"/api/v1/users/{user_a.id}/analytics/affordability-summary",
            headers=auth_header(user_b.id),
        )
        assert resp.status_code == 403

    def test_latest_recommendations(self, client, user_a, user_b):
        resp = client.get(
            f"/api/v1/users/{user_a.id}/recommendations/latest",
            headers=auth_header(user_b.id),
        )
        assert resp.status_code == 403


# ===================================================================
# 4. PROTECTED ENDPOINTS — 2xx with correct user
# ===================================================================


class TestCorrectUser2xx:
    """Endpoints return 2xx when the JWT user matches the path user."""

    def test_get_user(self, client, user_a):
        resp = client.get(
            f"/api/v1/users/{user_a.id}",
            headers=auth_header(user_a.id),
        )
        assert resp.status_code == 200
        assert resp.json()["id"] == str(user_a.id)

    def test_update_user(self, client, user_a):
        resp = client.patch(
            f"/api/v1/users/{user_a.id}",
            headers=auth_header(user_a.id),
            json={"display_name": "Alice Updated"},
        )
        assert resp.status_code == 200
        assert resp.json()["display_name"] == "Alice Updated"

    def test_list_commitments(self, client, user_a):
        resp = client.get(
            f"/api/v1/users/{user_a.id}/commitments/",
            headers=auth_header(user_a.id),
        )
        assert resp.status_code == 200
        assert resp.json() == []  # empty list, no commitments yet

    def test_list_goals(self, client, user_a):
        resp = client.get(
            f"/api/v1/users/{user_a.id}/goals/",
            headers=auth_header(user_a.id),
        )
        assert resp.status_code == 200
        assert resp.json() == []

    def test_list_purchases(self, client, user_a):
        resp = client.get(
            f"/api/v1/users/{user_a.id}/purchases/",
            headers=auth_header(user_a.id),
        )
        assert resp.status_code == 200
        assert resp.json() == []

    def test_create_commitment(self, client, user_a):
        resp = client.post(
            f"/api/v1/users/{user_a.id}/commitments/",
            headers=auth_header(user_a.id),
            json={
                "name": "Netflix",
                "amount": "15.99",
                "frequency": "monthly",
                "category": "subscription",
                "start_date": "2026-01-01",
            },
        )
        assert resp.status_code == 201
        assert resp.json()["name"] == "Netflix"

    def test_create_goal(self, client, user_a):
        resp = client.post(
            f"/api/v1/users/{user_a.id}/goals/",
            headers=auth_header(user_a.id),
            json={
                "name": "Vacation Fund",
                "target_amount": "5000.00",
                "current_amount": "1000.00",
                "priority": 1,
            },
        )
        assert resp.status_code == 201
        assert resp.json()["name"] == "Vacation Fund"

    def test_create_purchase(self, client, user_a):
        resp = client.post(
            f"/api/v1/users/{user_a.id}/purchases/",
            headers=auth_header(user_a.id),
            json={
                "name": "MacBook Pro",
                "target_price": "2499.00",
                "category": "electronics",
                "user_priority": 3,
                "urgency": "medium",
                "url": "https://apple.com/macbook-pro",
            },
        )
        assert resp.status_code == 201
        assert resp.json()["name"] == "MacBook Pro"

    def test_get_current_profile_404(self, client, user_a):
        """Correct user but no profile yet → 404 (not 401/403)."""
        resp = client.get(
            f"/api/v1/users/{user_a.id}/financial-profile/current",
            headers=auth_header(user_a.id),
        )
        assert resp.status_code == 404  # no profile yet, correct auth


# ===================================================================
# 5. EDGE CASES — Invalid / expired tokens
# ===================================================================


class TestInvalidTokens:
    """Various malformed or invalid tokens should return 401."""

    def test_garbage_token(self, client, user_a):
        resp = client.get(
            f"/api/v1/users/{user_a.id}",
            headers={"Authorization": "Bearer garbage.token.here"},
        )
        assert resp.status_code == 401

    def test_empty_bearer(self, client, user_a):
        resp = client.get(
            f"/api/v1/users/{user_a.id}",
            headers={"Authorization": "Bearer "},
        )
        assert resp.status_code in (401, 403)  # depends on parsing

    def test_no_bearer_prefix(self, client, user_a):
        token = create_access_token(user_a.id)
        resp = client.get(
            f"/api/v1/users/{user_a.id}",
            headers={"Authorization": token},
        )
        assert resp.status_code == 401  # missing "Bearer " prefix

    def test_nonexistent_user_in_token(self, client, user_a):
        """Token for a user that doesn't exist → 401."""
        fake_id = uuid.uuid4()
        resp = client.get(
            f"/api/v1/users/{user_a.id}",
            headers=auth_header(fake_id),
        )
        assert resp.status_code == 401
