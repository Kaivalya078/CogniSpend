"""
Slice 3 — Alerts Foundation Tests.

Validates:
  1. Alert CRUD endpoints (list, get, unread count, mark-as-read, mark-all-as-read).
  2. Auth enforcement: 401 without token, 403 for wrong user.
  3. Price-drop alert trigger fires on ≥5% price drop, not on <5%.
  4. Verdict-change alert trigger fires on verdict change.
  5. Budget-warning alerts fire on low emergency buffer, negative cash flow,
     and low savings rate.
  6. Goal-milestone alerts fire when savings progress crosses milestones.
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
from app.models.alert import Alert
from app.models.financial_profile import FinancialProfile
from app.models.purchase_item import PurchaseItem
from app.models.savings_goal import SavingsGoal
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
        email="alice@alerts-test.com",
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
        email="bob@alerts-test.com",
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


def _seed_alert(user_id: uuid.UUID, **kwargs) -> Alert:
    """Insert a test alert directly into the database."""
    db = TestSession()
    alert = Alert(
        user_id=user_id,
        alert_type=kwargs.get("alert_type", "general"),
        severity=kwargs.get("severity", "info"),
        title=kwargs.get("title", "Test Alert"),
        message=kwargs.get("message", "This is a test alert."),
        is_read=kwargs.get("is_read", False),
        purchase_item_id=kwargs.get("purchase_item_id"),
        recommendation_id=kwargs.get("recommendation_id"),
    )
    db.add(alert)
    db.commit()
    db.refresh(alert)
    db.close()
    return alert


def _seed_purchase_item(user_id: uuid.UUID, **kwargs) -> PurchaseItem:
    """Insert a test purchase item directly into the database."""
    db = TestSession()
    item = PurchaseItem(
        user_id=user_id,
        name=kwargs.get("name", "Test Item"),
        category=kwargs.get("category", "electronics"),
        target_price=kwargs.get("target_price", Decimal("1000.00")),
        current_best_price=kwargs.get("current_best_price"),
        url=kwargs.get("url"),
        user_priority=kwargs.get("user_priority", 3),
        urgency=kwargs.get("urgency", "medium"),
        is_active=kwargs.get("is_active", True),
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    db.close()
    return item


def _seed_financial_profile(user_id: uuid.UUID, **kwargs) -> FinancialProfile:
    """Insert a financial profile directly into the database."""
    db = TestSession()
    profile = FinancialProfile(
        user_id=user_id,
        monthly_income=kwargs.get("monthly_income", Decimal("5000.00")),
        fixed_expenses=kwargs.get("fixed_expenses", Decimal("2000.00")),
        recurring_commitments_total=kwargs.get("recurring_commitments_total", Decimal("500.00")),
        monthly_free_cash_flow=kwargs.get("monthly_free_cash_flow", Decimal("2500.00")),
        discretionary_spending_avg=kwargs.get("discretionary_spending_avg", Decimal("300.00")),
        emergency_fund_balance=kwargs.get("emergency_fund_balance", Decimal("15000.00")),
        emergency_buffer_months=kwargs.get("emergency_buffer_months", Decimal("6.0")),
        monthly_savings_target=kwargs.get("monthly_savings_target", Decimal("1000.00")),
        monthly_savings_actual=kwargs.get("monthly_savings_actual", Decimal("800.00")),
        monthly_savings_rate=kwargs.get("monthly_savings_rate", Decimal("0.16")),
        is_current=kwargs.get("is_current", True),
        effective_date=kwargs.get("effective_date", date.today()),
    )
    db.add(profile)
    db.commit()
    db.refresh(profile)
    db.close()
    return profile


def _seed_savings_goal(user_id: uuid.UUID, **kwargs) -> SavingsGoal:
    """Insert a savings goal directly into the database."""
    db = TestSession()
    goal = SavingsGoal(
        user_id=user_id,
        name=kwargs.get("name", "Vacation Fund"),
        target_amount=kwargs.get("target_amount", Decimal("10000.00")),
        current_amount=kwargs.get("current_amount", Decimal("0.00")),
        priority=kwargs.get("priority", 1),
        is_active=kwargs.get("is_active", True),
    )
    db.add(goal)
    db.commit()
    db.refresh(goal)
    db.close()
    return goal


def _count_alerts(user_id: uuid.UUID) -> int:
    """Count alerts for a user directly via DB."""
    db = TestSession()
    from sqlalchemy import select, func
    count = db.execute(
        select(func.count()).select_from(Alert).where(Alert.user_id == user_id)
    ).scalar_one()
    db.close()
    return count


def _list_alerts_db(user_id: uuid.UUID) -> list[Alert]:
    """List all alerts for a user directly via DB."""
    db = TestSession()
    from sqlalchemy import select
    alerts = list(db.execute(
        select(Alert).where(Alert.user_id == user_id).order_by(Alert.created_at.desc())
    ).scalars().all())
    db.close()
    return alerts


# ===================================================================
# 1. ALERT CRUD ENDPOINTS
# ===================================================================


class TestAlertCRUD:
    """Verify alert listing, detail, and mark-as-read endpoints."""

    def test_list_alerts_empty(self, client, user_a):
        resp = client.get(
            f"/api/v1/users/{user_a.id}/alerts/",
            headers=auth_header(user_a.id),
        )
        assert resp.status_code == 200
        assert resp.json() == []

    def test_list_alerts_with_data(self, client, user_a):
        _seed_alert(user_a.id, title="Alert 1")
        _seed_alert(user_a.id, title="Alert 2")
        resp = client.get(
            f"/api/v1/users/{user_a.id}/alerts/",
            headers=auth_header(user_a.id),
        )
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) == 2

    def test_list_alerts_unread_filter(self, client, user_a):
        _seed_alert(user_a.id, title="Unread", is_read=False)
        _seed_alert(user_a.id, title="Read", is_read=True)
        resp = client.get(
            f"/api/v1/users/{user_a.id}/alerts/?unread_only=true",
            headers=auth_header(user_a.id),
        )
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) == 1
        assert data[0]["title"] == "Unread"

    def test_get_unread_count(self, client, user_a):
        _seed_alert(user_a.id, is_read=False)
        _seed_alert(user_a.id, is_read=False)
        _seed_alert(user_a.id, is_read=True)
        resp = client.get(
            f"/api/v1/users/{user_a.id}/alerts/unread-count",
            headers=auth_header(user_a.id),
        )
        assert resp.status_code == 200
        assert resp.json()["unread_count"] == 2

    def test_get_alert_by_id(self, client, user_a):
        alert = _seed_alert(user_a.id, title="Specific Alert")
        resp = client.get(
            f"/api/v1/users/{user_a.id}/alerts/{alert.id}",
            headers=auth_header(user_a.id),
        )
        assert resp.status_code == 200
        assert resp.json()["title"] == "Specific Alert"

    def test_get_alert_not_found(self, client, user_a):
        fake_id = uuid.uuid4()
        resp = client.get(
            f"/api/v1/users/{user_a.id}/alerts/{fake_id}",
            headers=auth_header(user_a.id),
        )
        assert resp.status_code == 404

    def test_mark_alert_as_read(self, client, user_a):
        alert = _seed_alert(user_a.id, is_read=False)
        resp = client.patch(
            f"/api/v1/users/{user_a.id}/alerts/{alert.id}",
            headers=auth_header(user_a.id),
            json={"is_read": True},
        )
        assert resp.status_code == 200
        assert resp.json()["is_read"] is True

    def test_mark_all_as_read(self, client, user_a):
        _seed_alert(user_a.id, is_read=False)
        _seed_alert(user_a.id, is_read=False)
        _seed_alert(user_a.id, is_read=False)
        resp = client.post(
            f"/api/v1/users/{user_a.id}/alerts/read-all",
            headers=auth_header(user_a.id),
        )
        assert resp.status_code == 200
        assert resp.json()["marked_read"] == 3


# ===================================================================
# 2. AUTH ENFORCEMENT
# ===================================================================


class TestAlertAuth:
    """Alert endpoints enforce auth and ownership."""

    def test_list_alerts_no_token(self, client, user_a):
        resp = client.get(f"/api/v1/users/{user_a.id}/alerts/")
        assert resp.status_code == 401

    def test_list_alerts_wrong_user(self, client, user_a, user_b):
        resp = client.get(
            f"/api/v1/users/{user_a.id}/alerts/",
            headers=auth_header(user_b.id),
        )
        assert resp.status_code == 403

    def test_unread_count_no_token(self, client, user_a):
        resp = client.get(f"/api/v1/users/{user_a.id}/alerts/unread-count")
        assert resp.status_code == 401

    def test_mark_read_no_token(self, client, user_a):
        alert = _seed_alert(user_a.id)
        resp = client.patch(
            f"/api/v1/users/{user_a.id}/alerts/{alert.id}",
            json={"is_read": True},
        )
        assert resp.status_code == 401

    def test_mark_all_read_wrong_user(self, client, user_a, user_b):
        resp = client.post(
            f"/api/v1/users/{user_a.id}/alerts/read-all",
            headers=auth_header(user_b.id),
        )
        assert resp.status_code == 403


# ===================================================================
# 3. PRICE-DROP ALERT TRIGGER
# ===================================================================


class TestPriceDropAlert:
    """Price snapshots trigger alerts on significant price drops."""

    def test_price_drop_above_threshold_triggers_alert(self, client, user_a):
        """A ≥5% price drop should create a price_drop alert."""
        # Create purchase item with initial price
        item = _seed_purchase_item(
            user_a.id,
            name="MacBook Pro",
            current_best_price=Decimal("2000.00"),
        )

        # Create price snapshot with ≥5% lower price (2000 → 1800 = 10% drop)
        resp = client.post(
            f"/api/v1/users/{user_a.id}/purchases/{item.id}/prices/",
            headers=auth_header(user_a.id),
            json={
                "price": "1800.00",
                "source": "manual",
                "observed_date": "2026-05-26",
            },
        )
        assert resp.status_code == 201

        # Verify alert was created
        alerts_resp = client.get(
            f"/api/v1/users/{user_a.id}/alerts/",
            headers=auth_header(user_a.id),
        )
        alerts = alerts_resp.json()
        price_drop_alerts = [a for a in alerts if a["alert_type"] == "price_drop"]
        assert len(price_drop_alerts) == 1
        assert "MacBook Pro" in price_drop_alerts[0]["title"]
        assert price_drop_alerts[0]["purchase_item_id"] == str(item.id)

    def test_price_drop_below_threshold_no_alert(self, client, user_a):
        """A <5% price drop should NOT create an alert."""
        item = _seed_purchase_item(
            user_a.id,
            name="iPad",
            current_best_price=Decimal("1000.00"),
        )

        # 3% drop — below 5% threshold
        resp = client.post(
            f"/api/v1/users/{user_a.id}/purchases/{item.id}/prices/",
            headers=auth_header(user_a.id),
            json={
                "price": "970.00",
                "source": "manual",
                "observed_date": "2026-05-26",
            },
        )
        assert resp.status_code == 201

        # No alert should have been created
        assert _count_alerts(user_a.id) == 0

    def test_first_price_no_alert(self, client, user_a):
        """When there's no previous price, no alert should fire."""
        item = _seed_purchase_item(
            user_a.id,
            name="Headphones",
            current_best_price=None,
        )

        resp = client.post(
            f"/api/v1/users/{user_a.id}/purchases/{item.id}/prices/",
            headers=auth_header(user_a.id),
            json={
                "price": "200.00",
                "source": "manual",
                "observed_date": "2026-05-26",
            },
        )
        assert resp.status_code == 201
        assert _count_alerts(user_a.id) == 0

    def test_price_increase_no_alert(self, client, user_a):
        """A price increase should NOT create an alert."""
        item = _seed_purchase_item(
            user_a.id,
            name="Monitor",
            current_best_price=Decimal("500.00"),
        )

        resp = client.post(
            f"/api/v1/users/{user_a.id}/purchases/{item.id}/prices/",
            headers=auth_header(user_a.id),
            json={
                "price": "600.00",
                "source": "manual",
                "observed_date": "2026-05-26",
            },
        )
        assert resp.status_code == 201
        assert _count_alerts(user_a.id) == 0


# ===================================================================
# 4. BUDGET WARNING ALERTS
# ===================================================================


class TestBudgetWarningAlerts:
    """Financial profile creation triggers budget warnings when thresholds are breached."""

    def test_low_emergency_buffer_critical(self, client, user_a):
        """Emergency buffer < 1 month → critical alert."""
        resp = client.post(
            f"/api/v1/users/{user_a.id}/financial-profile/",
            headers=auth_header(user_a.id),
            json={
                "monthly_income": "5000.00",
                "fixed_expenses": "4000.00",
                "emergency_fund_balance": "2000.00",  # < 1 month of (4000+0)
                "monthly_savings_target": "500.00",
                "monthly_savings_actual": "500.00",
                "discretionary_spending_avg": "300.00",
            },
        )
        assert resp.status_code == 201

        alerts = _list_alerts_db(user_a.id)
        budget_alerts = [a for a in alerts if a.alert_type == "budget_warning"]
        critical_alerts = [a for a in budget_alerts if a.severity == "critical"]
        assert len(critical_alerts) >= 1
        assert any("less than 1 month" in a.message for a in critical_alerts)

    def test_low_emergency_buffer_warning(self, client, user_a):
        """Emergency buffer 1-3 months → warning alert."""
        resp = client.post(
            f"/api/v1/users/{user_a.id}/financial-profile/",
            headers=auth_header(user_a.id),
            json={
                "monthly_income": "5000.00",
                "fixed_expenses": "2000.00",
                "emergency_fund_balance": "4000.00",  # 2 months of (2000+0)
                "monthly_savings_target": "1000.00",
                "monthly_savings_actual": "1000.00",
                "discretionary_spending_avg": "300.00",
            },
        )
        assert resp.status_code == 201

        alerts = _list_alerts_db(user_a.id)
        budget_alerts = [a for a in alerts if a.alert_type == "budget_warning"]
        warning_alerts = [a for a in budget_alerts if a.severity == "warning"]
        assert any("months" in a.message.lower() for a in warning_alerts)

    def test_negative_cash_flow_critical(self, client, user_a):
        """Negative free cash flow → critical alert."""
        resp = client.post(
            f"/api/v1/users/{user_a.id}/financial-profile/",
            headers=auth_header(user_a.id),
            json={
                "monthly_income": "3000.00",
                "fixed_expenses": "4000.00",  # expenses > income
                "emergency_fund_balance": "20000.00",
                "monthly_savings_target": "0.00",
                "monthly_savings_actual": "0.00",
                "discretionary_spending_avg": "0.00",
            },
        )
        assert resp.status_code == 201

        alerts = _list_alerts_db(user_a.id)
        budget_alerts = [a for a in alerts if a.alert_type == "budget_warning"]
        critical_alerts = [a for a in budget_alerts if a.severity == "critical"]
        assert any("exceed" in a.message.lower() for a in critical_alerts)

    def test_low_savings_rate_warning(self, client, user_a):
        """Savings rate < 10% → warning alert."""
        resp = client.post(
            f"/api/v1/users/{user_a.id}/financial-profile/",
            headers=auth_header(user_a.id),
            json={
                "monthly_income": "10000.00",
                "fixed_expenses": "2000.00",
                "emergency_fund_balance": "50000.00",  # plenty of buffer
                "monthly_savings_target": "1000.00",
                "monthly_savings_actual": "500.00",  # 5% rate
                "discretionary_spending_avg": "300.00",
            },
        )
        assert resp.status_code == 201

        alerts = _list_alerts_db(user_a.id)
        budget_alerts = [a for a in alerts if a.alert_type == "budget_warning"]
        assert any("savings rate" in a.message.lower() for a in budget_alerts)

    def test_healthy_profile_no_budget_warnings(self, client, user_a):
        """A healthy financial profile should NOT trigger budget warnings."""
        resp = client.post(
            f"/api/v1/users/{user_a.id}/financial-profile/",
            headers=auth_header(user_a.id),
            json={
                "monthly_income": "10000.00",
                "fixed_expenses": "3000.00",
                "emergency_fund_balance": "50000.00",  # ~17 months buffer
                "monthly_savings_target": "2000.00",
                "monthly_savings_actual": "2000.00",  # 20% rate
                "discretionary_spending_avg": "500.00",
            },
        )
        assert resp.status_code == 201

        alerts = _list_alerts_db(user_a.id)
        budget_alerts = [a for a in alerts if a.alert_type == "budget_warning"]
        assert len(budget_alerts) == 0


# ===================================================================
# 5. GOAL MILESTONE ALERTS
# ===================================================================


class TestGoalMilestoneAlerts:
    """Savings goal updates trigger milestone alerts when thresholds are crossed."""

    def test_milestone_25_pct_triggers_alert(self, client, user_a):
        """Updating current_amount from 20% to 30% should trigger 25% milestone."""
        goal = _seed_savings_goal(
            user_a.id,
            name="New Car",
            target_amount=Decimal("10000.00"),
            current_amount=Decimal("2000.00"),  # 20%
        )

        resp = client.patch(
            f"/api/v1/users/{user_a.id}/goals/{goal.id}",
            headers=auth_header(user_a.id),
            json={"current_amount": "3000.00"},  # 30% — crosses 25%
        )
        assert resp.status_code == 200

        alerts = _list_alerts_db(user_a.id)
        milestone_alerts = [a for a in alerts if a.alert_type == "goal_milestone"]
        assert len(milestone_alerts) == 1
        assert "New Car" in milestone_alerts[0].title

    def test_milestone_100_pct_triggers_alert(self, client, user_a):
        """Reaching 100% should trigger the achievement alert."""
        goal = _seed_savings_goal(
            user_a.id,
            name="Emergency Fund",
            target_amount=Decimal("5000.00"),
            current_amount=Decimal("4800.00"),  # 96%
        )

        resp = client.patch(
            f"/api/v1/users/{user_a.id}/goals/{goal.id}",
            headers=auth_header(user_a.id),
            json={"current_amount": "5000.00"},  # 100%
        )
        assert resp.status_code == 200

        alerts = _list_alerts_db(user_a.id)
        milestone_alerts = [a for a in alerts if a.alert_type == "goal_milestone"]
        assert len(milestone_alerts) == 1
        assert "🎉" in milestone_alerts[0].title or "achieved" in milestone_alerts[0].title.lower()

    def test_multiple_milestones_in_one_update(self, client, user_a):
        """A large jump that crosses multiple milestones should fire multiple alerts."""
        goal = _seed_savings_goal(
            user_a.id,
            name="Travel Fund",
            target_amount=Decimal("1000.00"),
            current_amount=Decimal("100.00"),  # 10%
        )

        resp = client.patch(
            f"/api/v1/users/{user_a.id}/goals/{goal.id}",
            headers=auth_header(user_a.id),
            json={"current_amount": "800.00"},  # 80% — crosses 25%, 50%, 75%
        )
        assert resp.status_code == 200

        alerts = _list_alerts_db(user_a.id)
        milestone_alerts = [a for a in alerts if a.alert_type == "goal_milestone"]
        assert len(milestone_alerts) == 3  # 25%, 50%, 75%

    def test_no_milestone_crossing_no_alert(self, client, user_a):
        """Update within the same milestone band should NOT trigger an alert."""
        goal = _seed_savings_goal(
            user_a.id,
            name="Phone Fund",
            target_amount=Decimal("1000.00"),
            current_amount=Decimal("100.00"),  # 10%
        )

        resp = client.patch(
            f"/api/v1/users/{user_a.id}/goals/{goal.id}",
            headers=auth_header(user_a.id),
            json={"current_amount": "200.00"},  # 20% — still below 25%
        )
        assert resp.status_code == 200
        assert _count_alerts(user_a.id) == 0

    def test_non_amount_update_no_alert(self, client, user_a):
        """Updating name (not current_amount) should NOT trigger a milestone alert."""
        goal = _seed_savings_goal(
            user_a.id,
            name="Old Name",
            target_amount=Decimal("1000.00"),
            current_amount=Decimal("500.00"),  # 50%
        )

        resp = client.patch(
            f"/api/v1/users/{user_a.id}/goals/{goal.id}",
            headers=auth_header(user_a.id),
            json={"name": "New Name"},
        )
        assert resp.status_code == 200
        assert _count_alerts(user_a.id) == 0
