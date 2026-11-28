from fastapi import FastAPI

from app.database import Base, engine
from app.routers import categories, transactions

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Expense Tracker API", version="1.0.0")

app.include_router(categories.router)
app.include_router(transactions.router)


@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "ok"}