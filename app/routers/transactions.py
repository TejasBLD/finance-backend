from datetime import date, datetime, timezone
from typing import Optional, Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies.auth import get_current_user, require_admin, require_any_role
from app.models.transaction import Transaction, TransactionType
from app.models.user import User
from app.schemas.transaction import TransactionCreate, TransactionOut, TransactionUpdate

router = APIRouter(prefix="/transactions", tags=["Transactions"])


def _get_active_transaction(db: Session, transaction_id: int) -> Transaction:
    txn = (
        db.query(Transaction)
        .filter(Transaction.id == transaction_id, Transaction.deleted_at.is_(None))
        .first()
    )
    if not txn:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transaction not found")
    return txn


@router.get("/", response_model=list[TransactionOut], dependencies=[Depends(require_any_role)])
def list_transactions(
    db: Session = Depends(get_db),
    type: Optional[TransactionType] = Query(None),
    category: Optional[str] = Query(None),
    date_from: Optional[date] = Query(None),
    date_to: Optional[date] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
):
    """List transactions with optional filters. All authenticated roles."""
    if date_from and date_to and date_from > date_to:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="date_from cannot be later than date_to",
        )
    query = db.query(Transaction).filter(Transaction.deleted_at.is_(None))
    if type:
        query = query.filter(Transaction.type == type)
    if category:
        query = query.filter(Transaction.category == category.lower())
    if date_from:
        query = query.filter(Transaction.date >= date_from)
    if date_to:
        query = query.filter(Transaction.date <= date_to)
    return query.order_by(Transaction.date.desc()).offset(skip).limit(limit).all()


@router.post("/", response_model=TransactionOut, status_code=status.HTTP_201_CREATED)
def create_transaction(
    data: TransactionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """Create a new financial record. Admin only."""
    txn = Transaction(**data.model_dump(), created_by=current_user.id)
    db.add(txn)
    db.commit()
    db.refresh(txn)
    return txn


@router.get("/{transaction_id}", response_model=TransactionOut, dependencies=[Depends(require_any_role)])
def get_transaction(transaction_id: int, db: Session = Depends(get_db)):
    """Get a single transaction. All authenticated roles."""
    return _get_active_transaction(db, transaction_id)


@router.patch("/{transaction_id}", response_model=TransactionOut, dependencies=[Depends(require_admin)])
def update_transaction(transaction_id: int, data: TransactionUpdate, db: Session = Depends(get_db)):
    """Update a transaction. Admin only."""
    txn = _get_active_transaction(db, transaction_id)
    update_data = data.model_dump(exclude_unset=True)
    if "category" in update_data and update_data["category"]:
        update_data["category"] = update_data["category"].strip().lower()
    for field, value in update_data.items():
        setattr(txn, field, value)
    db.commit()
    db.refresh(txn)
    return txn


@router.delete("/{transaction_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_admin)])
def delete_transaction(transaction_id: int, db: Session = Depends(get_db)):
    """Soft-delete a transaction (sets deleted_at). Admin only."""
    txn = _get_active_transaction(db, transaction_id)
    txn.deleted_at = datetime.now(timezone.utc)
    db.commit()
