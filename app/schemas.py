from datetime import date, datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class TransactionType(str, Enum):
    income = "income"
    expense = "expense"


# ---------- Categories ----------

class CategoryCreate(BaseModel):
    name: str = Field(min_length=1, max_length=50)
    type: TransactionType


class CategoryUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=50)


class CategoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    type: TransactionType


# ---------- Transactions ----------

class TransactionBase(BaseModel):
    amount: int = Field(gt=0, description="Amount in rupiah")
    description: str | None = Field(default=None, max_length=255)
    transaction_date: date


class TransactionCreate(TransactionBase):
    category_id: int


class TransactionUpdate(BaseModel):
    amount: int | None = Field(default=None, gt=0)
    description: str | None = Field(default=None, max_length=255)
    transaction_date: date | None = None
    category_id: int | None = None


class TransactionResponse(TransactionBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    category: CategoryResponse
    created_at: datetime