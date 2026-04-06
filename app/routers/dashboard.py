from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies.auth import require_any_role, require_analyst_or_admin
from app.schemas.transaction import TransactionOut
from app.services import dashboard as dashboard_service

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/summary", dependencies=[Depends(require_any_role)])
def get_summary(db: Session = Depends(get_db)):
    """Total income, total expenses, net balance. All roles."""
    return dashboard_service.get_summary(db)


@router.get("/categories", dependencies=[Depends(require_analyst_or_admin)])
def get_category_breakdown(db: Session = Depends(get_db)):
    """Per-category totals split by type. Analyst + Admin."""
    return dashboard_service.get_category_breakdown(db)


@router.get("/trends", dependencies=[Depends(require_analyst_or_admin)])
def get_monthly_trends(
    year: Optional[int] = Query(None, description="Year to filter, e.g. 2024"),
    db: Session = Depends(get_db),
):
    """Monthly income vs expense totals. Analyst + Admin."""
    return dashboard_service.get_monthly_trends(db, year=year)


@router.get("/recent", response_model=list[TransactionOut], dependencies=[Depends(require_any_role)])
def get_recent_activity(
    limit: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db),
):
    """Most recent transactions. All roles."""
    return dashboard_service.get_recent_activity(db, limit=limit)
