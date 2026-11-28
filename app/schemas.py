from datetime import UTC, date, datetime
from enum import Enum
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, EmailStr, Field


def assume_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value


UtcDatetime = Annotated[datetime, AfterValidator(assume_utc)]

# Largest value a PostgreSQL INTEGER column can store. Ids and amounts above it
# are rejected during validation (422) instead of crashing the database query.
MAX_DB_INT = 2_147_483_647


class TransactionType(str, Enum):
    income = "income"
    expense = "expense"


# ---------- Users & auth ----------


class UserCreate(BaseModel):
    email: EmailStr = Field(examples=["Goat@example.com"])
    name: str = Field(min_length=1, max_length=100, examples=["Goat"])
    password: str = Field(min_length=8, max_length=128, examples=["password123"])


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    name: str
    created_at: UtcDatetime


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


# Categories


class CategoryCreate(BaseModel):
    name: str = Field(min_length=1, max_length=50, examples=["Food"])
    type: TransactionType


class CategoryUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=50)


class CategoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    type: TransactionType


# Transactions


class TransactionBase(BaseModel):
    amount: int = Field(
        gt=0, le=MAX_DB_INT, description="Amount in rupiah", examples=[25000]
    )
    description: str | None = Field(
        default=None, max_length=255, examples=["Lunch at Losciken"]
    )
    transaction_date: date = Field(examples=["2026-11-01"])


class TransactionCreate(TransactionBase):
    category_id: int = Field(ge=1, le=MAX_DB_INT, examples=[1])


class TransactionUpdate(BaseModel):
    amount: int | None = Field(default=None, gt=0, le=MAX_DB_INT)
    description: str | None = Field(default=None, max_length=255)
    transaction_date: date | None = None
    category_id: int | None = Field(default=None, ge=1, le=MAX_DB_INT)


class TransactionResponse(TransactionBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    category: CategoryResponse
    created_at: UtcDatetime


# Summary


class CategorySummary(BaseModel):
    category_id: int
    category_name: str
    type: TransactionType
    total: int
    transaction_count: int
    percentage: float


class MonthlySummary(BaseModel):
    month: str
    total_income: int
    total_expense: int
    balance: int
    transaction_count: int
    by_category: list[CategorySummary]
