"""
FastAPI application factory.
"""

from fastapi import FastAPI

from app.config import settings


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title=settings.app_title,
        version=settings.app_version,
        description="Personal Finance Purchase-Decision Intelligence Platform",
        docs_url="/docs",
        redoc_url="/redoc",
    )

    # CORS — allow the frontend dev server to reach the API
    from fastapi.middleware.cors import CORSMiddleware

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:3000",
            "http://127.0.0.1:3000",
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    _register_routers(app)
    _register_events(app)

    return app


def _register_routers(app: FastAPI) -> None:
    """Register all API routers."""
    from app.routers import (
        alerts,
        analytics,
        auth,
        decision,
        financial_profiles,
        price_snapshots,
        purchase_items,
        recommendations,
        recurring_commitments,
        sandbox,
        savings_goals,
        users,
    )

    # Auth routes live at /auth/* (outside versioned API prefix)
    app.include_router(auth.router)

    api_prefix = "/api/v1"
    app.include_router(users.router, prefix=api_prefix)
    app.include_router(financial_profiles.router, prefix=api_prefix)
    app.include_router(recurring_commitments.router, prefix=api_prefix)
    app.include_router(savings_goals.router, prefix=api_prefix)
    app.include_router(purchase_items.router, prefix=api_prefix)
    app.include_router(price_snapshots.router, prefix=api_prefix)
    app.include_router(recommendations.router, prefix=api_prefix)
    app.include_router(analytics.router, prefix=api_prefix)
    app.include_router(sandbox.router, prefix=api_prefix)
    app.include_router(alerts.router, prefix=api_prefix)
    app.include_router(decision.router, prefix=api_prefix)


def _register_events(app: FastAPI) -> None:
    """Register startup and shutdown events."""

    @app.get("/health", tags=["system"])
    def health_check() -> dict:
        return {
            "status": "healthy",
            "version": settings.app_version,
            "scoring_model": settings.scoring_model_version,
        }


app = create_app()
