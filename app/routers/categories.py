from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Category, Transaction
from app.schemas import CategoryCreate, CategoryResponse, CategoryUpdate, TransactionType

router = APIRouter(prefix="/api/v1/categories", tags=["Categories"])


def get_category_or_404(db: Session, category_id: int) -> Category:
    category = db.get(Category, category_id)
    if category is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Category not found",
        )
    return category


def ensure_name_available(db: Session, name: str, exclude_id: int | None = None) -> None:
    query = select(Category).where(func.lower(Category.name) == name.lower())
    existing = db.scalar(query)
    if existing is not None and existing.id != exclude_id:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A category with this name already exists",
        )


@router.get("", response_model=list[CategoryResponse])
def list_categories(type: TransactionType | None = None, db: Session = Depends(get_db)):
    query = select(Category).order_by(Category.name)
    if type is not None:
        query = query.where(Category.type == type)
    return db.scalars(query).all()


@router.post("", response_model=CategoryResponse, status_code=status.HTTP_201_CREATED)
def create_category(payload: CategoryCreate, db: Session = Depends(get_db)):
    ensure_name_available(db, payload.name)
    category = Category(**payload.model_dump())
    db.add(category)
    db.commit()
    db.refresh(category)
    return category


@router.patch("/{category_id}", response_model=CategoryResponse)
def update_category(
    category_id: int,
    payload: CategoryUpdate,
    db: Session = Depends(get_db),
):
    category = get_category_or_404(db, category_id)
    if payload.name is not None:
        ensure_name_available(db, payload.name, exclude_id=category.id)
        category.name = payload.name
    db.commit()
    db.refresh(category)
    return category


@router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_category(category_id: int, db: Session = Depends(get_db)):
    category = get_category_or_404(db, category_id)
    usage_query = (
        select(func.count())
        .select_from(Transaction)
        .where(Transaction.category_id == category.id)
    )
    usage_count = db.scalar(usage_query)
    if usage_count > 0:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Category is used by {usage_count} transaction(s) and cannot be deleted",
        )
    db.delete(category)
    db.commit()