# CogniSpend

A purchase-decision assistant. Tell it what you want to buy and it scores the purchase against your finances — income, commitments, savings goals, emergency buffer, price trends — and returns a verdict with an explanation.

> **Status: work in progress.** Backend (Phases 1–2) and the first frontend build (Phase 3) are done. See [Roadmap](#roadmap).

## Tech stack

| Layer | Tech |
|-------|------|
| Backend | FastAPI, SQLAlchemy 2, Alembic, Pydantic v2 |
| Database | PostgreSQL |
| Auth | JWT (python-jose), bcrypt |
| Frontend | Next.js (App Router), React, TypeScript, Tailwind CSS, axios |
| Tests | pytest, httpx |

## What's done

### Phase 1 — Backend core
- Users, financial profiles, recurring commitments, savings goals
- Purchase items and price snapshots, with price normalization and trend analysis
- Analytics services: affordability, cash-flow volatility, spending patterns
- Recommendation engine: multi-factor scoring, constraints, thresholds, human-readable explanations
- Public `/sandbox` scoring endpoint (no account needed)

### Phase 2 — Auth, alerts, decision flow
- **Auth:** register, login, refresh, set-password (for legacy users); JWT bearer tokens
- **Authorization:** ownership checks on all user-scoped endpoints
- **Alerts:** stored in an `alerts` table, auto-triggered on
  - price drops of 5% or more
  - recommendation verdict changes
  - budget warnings (low emergency buffer, negative free cash flow, low savings rate)
  - savings-goal milestones (25 / 50 / 75 / 100%)
- **Decision flow:** one call, `POST /api/v1/users/{user_id}/decide/`, evaluates a purchase end to end
- 74 tests passing at the Phase 2 checkpoint (see `PHASE2_CHECKPOINT.md`)

### Phase 3 — Frontend
Dark-theme Next.js app in `frontend/` with:
- Login and register
- **Decide** (main screen): purchase form, animated score gauge, verdict badge, expandable factor breakdown, warnings and suggestions
- Dashboard, alerts (filter, mark read), financial profile, public sandbox
- Axios client with auth interceptor and token refresh; CORS enabled for `localhost:3000`

Details in `PHASE3_CHECKPOINT.md`.

## Project layout

```
app/
  main.py            FastAPI app, router registration, CORS
  config.py          Settings from env
  models/            SQLAlchemy models
  schemas/           Pydantic schemas
  routers/           HTTP endpoints
  services/          Business logic (analytics, pricing, recommendation, alerts, auth, decision)
alembic/             Database migrations
tests/               pytest suites
frontend/            Next.js app
```

## Getting started

### Backend

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                 # set DATABASE_URL and SECRET_KEY
alembic upgrade head
uvicorn app.main:app --reload
```

API docs: http://localhost:8000/docs

### Frontend

```bash
cd frontend
npm install
npm run dev
```

App: http://localhost:3000

### Tests

```bash
python -m pytest tests/ -v
```

## API overview

Auth routes are at `/auth/*`; everything else is under `/api/v1`.

| Area | Endpoints |
|------|-----------|
| Auth | `/auth/register`, `/auth/login`, `/auth/refresh`, `/auth/set-password` |
| Resources | users, financial profiles, recurring commitments, savings goals, purchase items, price snapshots |
| Analysis | recommendations, analytics |
| Alerts | `GET /users/{id}/alerts/`, `/unread-count`, `PATCH /{alert_id}`, `POST /read-all` |
| Decision | `POST /users/{id}/decide/` |
| Public | `POST /sandbox/...` |

All user-scoped endpoints require a `Bearer` token. Full schema at `/docs`.

## Known caveats
- Legacy users without a password must call `/auth/set-password` before using protected endpoints.
- Migrations must be applied for alerts to work.

## Roadmap
- [ ] Frontend: purchase items, price history, savings goals, and recurring commitments screens
- [ ] Frontend tests
- [ ] Deployment and CI
- [ ] Automated price fetching (currently prices are entered as snapshots)
