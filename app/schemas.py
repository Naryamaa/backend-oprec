from datetime import date, datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class TransactionType(str, Enum):
    income = "income"
    expense = "expense"


class TransactionCreate(BaseModel):
    type: TransactionType
    amount: int = Field(gt=0, description="Amount in rupiah")
    description: str | None = Field(default=None, max_length=255)
    transaction_date: date


class TransactionUpdate(BaseModel):
    type: TransactionType | None = None
    amount: int | None = Field(default=None, gt=0)
    description: str | None = Field(default=None, max_length=255)
    transaction_date: date | None = None


class TransactionResponse(TransactionCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime