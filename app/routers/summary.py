from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import Category, Transaction, User
from app.schemas import CategorySummary, MonthlySummary, TransactionType

router = APIRouter(prefix="/api/v1/summary", tags=["Summary"])


def month_range(month: str) -> tuple[date, date]:
    year, month_number = map(int, month.split("-"))
    start_date = date(year, month_number, 1)
    if month_number == 12:
        end_date = date(year + 1, 1, 1)
    else:
        end_date = date(year, month_number + 1, 1)
    return start_date, end_date


@router.get("", response_model=MonthlySummary)
def get_monthly_summary(
    month: str = Query(
        description="Month in YYYY-MM format",
        examples=["2026-11"],
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    start_date, end_date = month_range(month)

    total_amount = func.sum(Transaction.amount)
    query = (
        select(
            Category.id,
            Category.name,
            Category.type,
            total_amount.label("total"),
            func.count(Transaction.id).label("transaction_count"),
        )
        .select_from(Transaction)
        .join(Transaction.category)
        .where(
            Category.user_id == current_user.id,
            Transaction.transaction_date >= start_date,
            Transaction.transaction_date < end_date,
        )
        .group_by(Category.id, Category.name, Category.type)
        .order_by(total_amount.desc())
    )
    rows = db.execute(query).all()

    total_income = sum(row.total for row in rows if row.type == TransactionType.income)
    total_expense = sum(row.total for row in rows if row.type == TransactionType.expense)

    by_category = []
    for row in rows:
        type_total = total_income if row.type == TransactionType.income else total_expense
        percentage = round(row.total / type_total * 100, 1) if type_total else 0.0
        by_category.append(
            CategorySummary(
                category_id=row.id,
                category_name=row.name,
                type=row.type,
                total=row.total,
                transaction_count=row.transaction_count,
                percentage=percentage,
            )
        )

    return MonthlySummary(
        month=month,
        total_income=total_income,
        total_expense=total_expense,
        balance=total_income - total_expense,
        transaction_count=sum(row.transaction_count for row in rows),
        by_category=by_category,
    )