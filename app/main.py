from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from app.database import Base, engine
from app.routers import auth, dashboard, transactions, users
from config import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Create all tables on startup (Alembic handles migrations in production)."""
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title=settings.APP_NAME,
    description="""
## Finance Dashboard API

A role-based financial records management backend.

### Roles
| Role     | Permissions |
|----------|-------------|
| `viewer`   | View dashboard summary and recent activity |
| `analyst`  | Everything viewer can do + filter records, category breakdown, trends |
| `admin`    | Full access: create/update/delete records and manage users |

### Quick Start
1. Register via `POST /auth/register`
2. Login via `POST /auth/login` to get a Bearer token
3. Pass the token in the `Authorization: Bearer <token>` header

> **Note:** The first admin user must be seeded directly via `POST /users/` using another admin account,
> or by running the seed script: `python seed.py`
    """,
    version="1.0.0",
    lifespan=lifespan,
)

# CORS — open for local development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Global exception handlers ────────────────────────────────────────────────

@app.exception_handler(ValidationError)
async def validation_exception_handler(request: Request, exc: ValidationError):
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"detail": exc.errors()},
    )


@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    if settings.DEBUG:
        raise exc
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "An unexpected error occurred"},
    )


# ── Routers ──────────────────────────────────────────────────────────────────

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(transactions.router)
app.include_router(dashboard.router)


@app.get("/", tags=["Health"])
def root():
    return {"status": "ok", "app": settings.APP_NAME, "docs": "/docs"}
