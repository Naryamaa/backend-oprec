from datetime import date
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.dependencies import CurrentUser, DbSession, PathId
from app.models import Category, Transaction, User
from app.schemas import (
    MAX_DB_INT,
    TransactionCreate,
    TransactionResponse,
    TransactionType,
    TransactionUpdate,
)

router = APIRouter(prefix="/api/v1/transactions", tags=["Transactions"])


def user_transactions_query(user: User):
    return (
        select(Transaction)
        .join(Transaction.category)
        .where(Category.user_id == user.id)
        .options(selectinload(Transaction.category))
    )


def get_transaction_or_404(db: Session, transaction_id: int, user: User) -> Transaction:
    query = user_transactions_query(user).where(Transaction.id == transaction_id)
    transaction = db.scalar(query)
    if transaction is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transaction not found",
        )
    return transaction


def ensure_category_owned(db: Session, category_id: int, user: User) -> None:
    query = select(Category).where(
        Category.id == category_id, Category.user_id == user.id
    )
    if db.scalar(query) is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Category not found",
        )


@router.get("", response_model=list[TransactionResponse])
def list_transactions(
    db: DbSession,
    current_user: CurrentUser,
    category_id: Annotated[int | None, Query(ge=1, le=MAX_DB_INT)] = None,
    type: TransactionType | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0, le=MAX_DB_INT)] = 0,
):
    """List your transactions, newest first, with optional filters."""
    if start_date and end_date and start_date > end_date:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="start_date must be before or equal to end_date",
        )

    query = user_transactions_query(current_user)

    if category_id is not None:
        query = query.where(Transaction.category_id == category_id)
    if type is not None:
        query = query.where(Category.type == type)
    if start_date is not None:
        query = query.where(Transaction.transaction_date >= start_date)
    if end_date is not None:
        query = query.where(Transaction.transaction_date <= end_date)

    query = (
        query.order_by(Transaction.transaction_date.desc(), Transaction.id.desc())
        .offset(offset)
        .limit(limit)
    )
    return db.scalars(query).all()


@router.post(
    "", response_model=TransactionResponse, status_code=status.HTTP_201_CREATED
)
def create_transaction(
    payload: TransactionCreate, db: DbSession, current_user: CurrentUser
):
    """Record an income or expense. The type comes from the category."""
    ensure_category_owned(db, payload.category_id, current_user)
    transaction = Transaction(**payload.model_dump())
    db.add(transaction)
    db.commit()
    db.refresh(transaction)
    return transaction


@router.get("/{transaction_id}", response_model=TransactionResponse)
def get_transaction(transaction_id: PathId, db: DbSession, current_user: CurrentUser):
    """Get one of your transactions."""
    return get_transaction_or_404(db, transaction_id, current_user)


@router.patch("/{transaction_id}", response_model=TransactionResponse)
def update_transaction(
    transaction_id: PathId,
    payload: TransactionUpdate,
    db: DbSession,
    current_user: CurrentUser,
):
    """Update only the fields you send."""
    transaction = get_transaction_or_404(db, transaction_id, current_user)
    changes = payload.model_dump(exclude_unset=True)
    if "category_id" in changes:
        ensure_category_owned(db, changes["category_id"], current_user)
    for field, value in changes.items():
        setattr(transaction, field, value)
    db.commit()
    db.refresh(transaction)
    return transaction


@router.delete("/{transaction_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_transaction(
    transaction_id: PathId, db: DbSession, current_user: CurrentUser
):
    """Delete one of your transactions."""
    transaction = get_transaction_or_404(db, transaction_id, current_user)
    db.delete(transaction)
    db.commit()
