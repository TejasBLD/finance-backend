from datetime import datetime
from typing import Optional
from sqlalchemy import func, extract
from sqlalchemy.orm import Session
from app.models.transaction import Transaction, TransactionType


def _base_query(db: Session):
    return db.query(Transaction).filter(Transaction.deleted_at.is_(None))


def get_summary(db: Session) -> dict:
    rows = (
        db.query(
            Transaction.type,
            func.sum(Transaction.amount).label("total"),
        )
        .filter(Transaction.deleted_at.is_(None))
        .group_by(Transaction.type)
        .all()
    )
    totals = {row.type: row.total for row in rows}
    income = totals.get(TransactionType.income, 0.0)
    expense = totals.get(TransactionType.expense, 0.0)
    return {
        "total_income": round(income, 2),
        "total_expenses": round(expense, 2),
        "net_balance": round(income - expense, 2),
    }


def get_category_breakdown(db: Session) -> list:
    rows = (
        db.query(
            Transaction.category,
            Transaction.type,
            func.sum(Transaction.amount).label("total"),
            func.count(Transaction.id).label("count"),
        )
        .filter(Transaction.deleted_at.is_(None))
        .group_by(Transaction.category, Transaction.type)
        .order_by(Transaction.category)
        .all()
    )
    return [
        {"category": row.category, "type": row.type, "total": round(row.total, 2), "count": row.count}
        for row in rows
    ]


def get_monthly_trends(db: Session, year: Optional[int] = None) -> list:
    target_year = year or datetime.now().year
    rows = (
        db.query(
            extract("month", Transaction.date).label("month"),
            Transaction.type,
            func.sum(Transaction.amount).label("total"),
        )
        .filter(
            Transaction.deleted_at.is_(None),
            extract("year", Transaction.date) == target_year,
        )
        .group_by("month", Transaction.type)
        .order_by("month")
        .all()
    )
    months: dict = {}
    for row in rows:
        m = int(row.month)
        if m not in months:
            months[m] = {"month": m, "income": 0.0, "expense": 0.0}
        months[m][row.type.value] = round(row.total, 2)
    return list(months.values())


def get_recent_activity(db: Session, limit: int = 10) -> list:
    return (
        _base_query(db)
        .order_by(Transaction.created_at.desc())
        .limit(limit)
        .all()
    )
