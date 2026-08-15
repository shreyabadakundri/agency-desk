from contextlib import asynccontextmanager

import email_validator
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Allow demo addresses like *@pixelstudio.test in local/dev environments.
email_validator.TEST_ENVIRONMENT = True

from app.routers import auth, comments, dashboard, files, invites, overview, projects, tasks, team, time_entries


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Schema is managed by Alembic (`alembic upgrade head`). Seed with `python seed.py`.
    yield


app = FastAPI(title="AgencyDesk API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:5174", "http://127.0.0.1:5174"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api")
app.include_router(projects.router, prefix="/api")
app.include_router(tasks.router, prefix="/api")
app.include_router(comments.router, prefix="/api")
app.include_router(time_entries.router, prefix="/api")
app.include_router(files.router, prefix="/api")
app.include_router(dashboard.router, prefix="/api")
app.include_router(invites.router, prefix="/api")
app.include_router(overview.router, prefix="/api")
app.include_router(team.router, prefix="/api")


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/")
def root():
    return {
        "message": "AgencyDesk API is running. Open the app at http://localhost:5173",
        "docs": "http://localhost:8000/docs",
        "health": "http://localhost:8000/api/health",
    }
