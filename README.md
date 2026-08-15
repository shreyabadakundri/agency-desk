# AgencyDesk

Multi-tenant client & project management platform for agency-client work (Sapyon take-home assignment).

AgencyDesk — A multi-tenant agency–client project management platform with Trello-style kanban boards, task assignment, time tracking, file approvals, and role-based client portals, built with React, FastAPI, and MySQL.

**Stack:** React + Vite · FastAPI + SQLAlchemy · **MySQL**

## Quick start (< 10 minutes)

### Prerequisites

- Docker Desktop (MySQL)
- Python 3.11+
- Node.js 18+

### 1. Start MySQL

```bash
docker compose up -d
```

### 2. Backend

```bash
cd backend
python -m venv .venv

# Windows
.venv\Scripts\activate

pip install -r requirements.txt
copy .env.example .env
alembic upgrade head
python seed.py
uvicorn app.main:app --reload --port 8000
```

### 3. Frontend

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173

## Demo accounts

All passwords: `password123`

| Email | Role |
|-------|------|
| admin@pixelstudio.test | Pixel Studio admin (full access) |
| member@pixelstudio.test | Pixel Studio member (assigned projects only) |
| admin@northwind.test | Northwind Creative admin |
| client@example.com | Client portal for **Acme Corp** and **Globex Inc** |

## Features (per assignment scope)

| Feature | Implementation |
|---------|----------------|
| Task boards | Kanban by status; priority, assignee, due date, internal flag |
| Client portal | `/portal` login, context picker, comments only, file approval |
| Time tracking | Agency logs hours per task; project dashboard totals |
| File uploads | Internal/client-visible flag; client approve / request changes |
| Dashboard | Per-project task counts by status + hours (role-scoped) |
| Multi-tenancy | `agency_id` on all tenant data; JWT context per agency/client |

## Tests & verification

```bash
cd backend
pytest -v
```

Live API check (server running + seeded):

```bash
python scripts/verify_isolation.py
```

## API docs

http://localhost:8000/docs

## Loom video (required for submission)

Record a 3–5 minute walkthrough:

1. Agency admin vs client portal login
2. Internal vs client-visible tasks (including search)
3. Time tracking and file approval
4. Schema / tenant isolation in `DESIGN.md`

Add your Loom URL here before submitting: `[YOUR LOOM URL]`

## Project structure

```
backend/           FastAPI, models, Alembic migrations, tests, seed
frontend/          React SPA
docker-compose.yml MySQL
DESIGN.md          Architecture write-up
```
