from fastapi import FastAPI, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, RedirectResponse

from app.config import settings
from app.database import Base, engine
from app.routers import auth, categories, summary, transactions, users

Base.metadata.create_all(bind=engine)

API_DESCRIPTION = """
Track personal income and expenses, organize them into categories,
and get monthly summaries ready for charts.

## Authentication

1. Create an account with `POST /api/v1/auth/register`.
2. Log in with `POST /api/v1/auth/login` using **form data**:
   `username` = your **email**, `password` = your password.
3. Send the returned token with every request:
   `Authorization: Bearer <access_token>`.

In this page, click **Authorize** and enter your email and password.
Tokens expire after 60 minutes.

## Conventions

- Amounts are integers in **rupiah**.
- Dates use `YYYY-MM-DD`; timestamps are ISO 8601 in UTC.
- Errors always have a `detail` field.
"""

TAGS_METADATA = [
    {"name": "Auth", "description": "Register and log in to get an access token."},
    {"name": "Users", "description": "The currently logged-in user."},
    {"name": "Categories", "description": "Your own income and expense categories."},
    {
        "name": "Transactions",
        "description": "Income and expense records, with filters and pagination.",
    },
    {"name": "Summary", "description": "Monthly totals and per-category breakdowns."},
    {"name": "Health", "description": "Service status."},
]

app = FastAPI(
    title="Expense Tracker API",
    version="1.0.0",
    description=API_DESCRIPTION,
    openapi_tags=TAGS_METADATA,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    errors = [
        {key: value for key, value in error.items() if key not in ("input", "url")}
        for error in exc.errors()
    ]
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content={"detail": jsonable_encoder(errors)},
    )


app.include_router(auth.router)
app.include_router(users.router)
app.include_router(categories.router)
app.include_router(transactions.router)
app.include_router(summary.router)


@app.get("/", include_in_schema=False)
def root():
    return RedirectResponse(url="/docs")  # biar abang panitia lgsg ke doc hehe


@app.get("/health", tags=["Health"])
def health_check():
    """Check that the service is running."""
    return {"status": "ok"}
