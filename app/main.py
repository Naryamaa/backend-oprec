from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException, Query, status

from app.schemas import TransactionCreate, TransactionResponse, TransactionUpdate

app = FastAPI(title="Expense Tracker API", version="1.0.0")

# Temporary in-memory storage (replaced by a database in phase 2)
transactions: list[dict] = []
next_id = 1


def find_transaction(transaction_id: int) -> dict:
    for transaction in transactions:
        if transaction["id"] == transaction_id:
            return transaction
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Transaction not found",
    )


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.post(
    "/api/v1/transactions",
    response_model=TransactionResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_transaction(payload: TransactionCreate):
    global next_id
    transaction = {
        "id": next_id,
        **payload.model_dump(),
        "created_at": datetime.now(timezone.utc),
    }
    transactions.append(transaction)
    next_id += 1
    return transaction


@app.get("/api/v1/transactions", response_model=list[TransactionResponse])
def list_transactions(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    return transactions[offset : offset + limit]


@app.get("/api/v1/transactions/{transaction_id}", response_model=TransactionResponse)
def get_transaction(transaction_id: int):
    return find_transaction(transaction_id)


@app.patch("/api/v1/transactions/{transaction_id}", response_model=TransactionResponse)
def update_transaction(transaction_id: int, payload: TransactionUpdate):
    transaction = find_transaction(transaction_id)
    changes = payload.model_dump(exclude_unset=True)
    transaction.update(changes)
    return transaction


@app.delete(
    "/api/v1/transactions/{transaction_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_transaction(transaction_id: int):
    transaction = find_transaction(transaction_id)
    transactions.remove(transaction)