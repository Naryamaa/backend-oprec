# Expense Tracker API

[![CI](https://github.com/Naryamaa/backend-oprec/actions/workflows/ci.yml/badge.svg)](https://github.com/Naryamaa/backend-oprec/actions/workflows/ci.yml)

A RESTful API for tracking personal income and expenses. Users organize transactions into their own categories, filter and page through them, and get monthly summaries that are ready to draw as charts.

Built with **FastAPI**, **SQLAlchemy**, and **JWT authentication**.

**Live API:** https://expense-tracker-api-naryamaa.vercel.app (interactive docs: [https://expense-tracker-api-naryamaa.vercel.app/docs](https://expense-tracker-api-naryamaa.vercel.app/docs))

---

## Features

- **Accounts and login**: registration with hashed passwords (Argon2), JWT bearer tokens, and a temporary lockout after repeated failed logins.
- **Per-user data**: every category and transaction belongs to one user; other users' data is never visible.
- **Categories**: income or expense categories, unique per user (case-insensitive).
- **Transactions**: full CRUD, partial updates with `PATCH`, filters by type, category, and date range, and pagination.
- **Monthly summary**: total income, total expense, balance, and a per-category breakdown with percentages.
- **Interactive docs**: OpenAPI / Swagger UI at `/docs`, generated from the code.
- **Quality checks**: 43 automated tests (pytest), linting and formatting (Ruff), and GitHub Actions CI on every push.
- **Postman collection**: every endpoint, with scripts that log in, chain ids between requests, and clean up after themselves.

## Tech stack

| Purpose | Tool |
|---|---|
| Language | Python 3.12 |
| Web framework | FastAPI |
| Database | SQLite (local), PostgreSQL (production) |
| ORM | SQLAlchemy 2 |
| Validation and settings | Pydantic, pydantic-settings |
| Auth | PyJWT (HS256), pwdlib with Argon2 |
| Testing | pytest, Postman / Newman |
| Code quality | Ruff, GitHub Actions |
| Hosting | Vercel (API), Neon (PostgreSQL) |

---

## Getting started

### Prerequisites

- Python 3.12 or newer
- Git

### 1. Clone and install

```bash
git clone https://github.com/Naryamaa/backend-oprec.git
cd backend-oprec
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure

Copy the example settings file:

```bash
cp .env.example .env
```

Generate a secret key and put it in `.env` as `SECRET_KEY`:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

| Variable | Description | Default |
|---|---|---|
| `SECRET_KEY` | Key used to sign JWTs. **Required**, keep it private. | none |
| `DATABASE_URL` | SQLAlchemy database URL | `sqlite:///./expense_tracker.db` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Token lifetime | `60` |
| `LOGIN_MAX_ATTEMPTS` | Failed logins allowed per email within the lockout window | `5` |
| `LOGIN_LOCKOUT_MINUTES` | Length of the lockout window | `5` |
| `CORS_ORIGINS` | Allowed frontend origins, as a JSON list | `["http://localhost:3000", "http://localhost:5173"]` |

### 3. Run

```bash
fastapi dev app/main.py
```

- API: http://127.0.0.1:8000
- Interactive docs: http://127.0.0.1:8000/docs

Tables are created automatically on first start.

---

## Authentication

1. **Register**: `POST /api/v1/auth/register` with JSON `{"email", "name", "password"}`. Passwords must be 8 to 128 characters.
2. **Log in**: `POST /api/v1/auth/login` using **form data** (`application/x-www-form-urlencoded`), following the OAuth2 password flow:
   - `username` = your **email**
   - `password` = your password
3. **Use the token**: send it in every request to a protected endpoint:
   ```
   Authorization: Bearer <access_token>
   ```

Tokens expire after 60 minutes. After 5 failed logins for the same email within 5 minutes, further attempts for that email get `429 Too Many Requests` with a `Retry-After` header (in seconds) until the oldest failure is more than 5 minutes old. A successful login resets the count. In `/docs`, click **Authorize** and enter your email and password; the `client_id` and `client_secret` fields can stay empty.

---

## API reference

All endpoints except Health and Auth require a bearer token.

| Method | Path | Description | Success |
|---|---|---|---|
| `GET` | `/health` | Service status | 200 |
| `POST` | `/api/v1/auth/register` | Create an account | 201 |
| `POST` | `/api/v1/auth/login` | Log in, receive a token | 200 |
| `GET` | `/api/v1/users/me` | Current user's profile | 200 |
| `GET` | `/api/v1/categories` | List your categories (`?type=income\|expense`) | 200 |
| `POST` | `/api/v1/categories` | Create a category | 201 |
| `PATCH` | `/api/v1/categories/{id}` | Rename a category | 200 |
| `DELETE` | `/api/v1/categories/{id}` | Delete an unused category | 204 |
| `GET` | `/api/v1/transactions` | List your transactions, newest first | 200 |
| `POST` | `/api/v1/transactions` | Record a transaction | 201 |
| `GET` | `/api/v1/transactions/{id}` | Get one transaction | 200 |
| `PATCH` | `/api/v1/transactions/{id}` | Update only the fields you send | 200 |
| `DELETE` | `/api/v1/transactions/{id}` | Delete a transaction | 204 |
| `GET` | `/api/v1/summary?month=YYYY-MM` | Monthly totals and breakdown | 200 |

### Transaction filters

`GET /api/v1/transactions` accepts, in any combination:

| Parameter | Example | Meaning |
|---|---|---|
| `type` | `expense` | Only income or only expense |
| `category_id` | `3` | Only one category |
| `start_date`, `end_date` | `2026-11-01`, `2026-11-30` | Inclusive date range |
| `limit` | `20` | Page size, 1 to 100 (default 20) |
| `offset` | `40` | Rows to skip (default 0) |

### Example: create a transaction

```bash
curl -X POST http://127.0.0.1:8000/api/v1/transactions \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{"amount": 25000, "description": "Lunch", "transaction_date": "2026-11-28", "category_id": 1}'
```

```json
{
  "amount": 25000,
  "description": "Lunch",
  "transaction_date": "2026-11-28",
  "id": 1,
  "category": {"id": 1, "name": "Makan", "type": "expense"},
  "created_at": "2026-11-28T05:00:00Z"
}
```

### Example: monthly summary

`GET /api/v1/summary?month=2026-11`

```json
{
  "month": "2026-11",
  "total_income": 5000000,
  "total_expense": 100000,
  "balance": 4900000,
  "transaction_count": 4,
  "by_category": [
    {"category_id": 2, "category_name": "Gaji", "type": "income", "total": 5000000, "transaction_count": 1, "percentage": 100.0},
    {"category_id": 1, "category_name": "Makan", "type": "expense", "total": 50000, "transaction_count": 2, "percentage": 50.0},
    {"category_id": 3, "category_name": "Transport", "type": "expense", "total": 50000, "transaction_count": 1, "percentage": 50.0}
  ]
}
```

Percentages are calculated within each type, so the expense categories add up to 100%.

### Conventions

- Amounts are **integers in rupiah**, which avoids floating-point rounding errors.
- Dates use `YYYY-MM-DD`; timestamps are ISO 8601 in **UTC** (ending in `Z`).
- Every error response has a `detail` field.

### Status codes

| Code | Meaning |
|---|---|
| `400` | Request is well-formed but invalid, e.g. an unknown category or a backwards date range |
| `401` | Missing, invalid, or expired token, or wrong email/password |
| `404` | Not found, including other users' data |
| `409` | Conflict: duplicate email or category name, or deleting a category that is still in use |
| `429` | Too many failed logins for this email; wait the number of seconds in `Retry-After` |
| `422` | Validation error; `detail` lists each field (`loc`) and the problem (`msg`) |

---

## Testing

### Automated tests

```bash
pytest -v
```

43 tests cover authentication, the login lockout, validation, filters, pagination, the summary calculations, and **user isolation** (one user can never read, change, or delete another user's data). Each test runs against a fresh in-memory database, so tests never touch your real data.

### Linting and formatting

```bash
ruff check .
ruff format --check .
```

GitHub Actions runs all three checks on every push (see the badge at the top).

### Postman

The `postman/` folder contains:

- `expense-tracker.postman_collection.json`: every endpoint, with test scripts
- `local.postman_environment.json`: points the collection at `http://127.0.0.1:8000`
- `production.postman_environment.json`: points it at the live API

**In the Postman app:** Import the files, select the **Local** or **Production** environment, and run the collection. The Login request saves the token automatically and every other request uses it.

**From the command line**, against your local server (start it first):

```bash
npx newman run postman/expense-tracker.postman_collection.json -e postman/local.postman_environment.json
```

Or against the live deployment:

```bash
npx newman run postman/expense-tracker.postman_collection.json -e postman/production.postman_environment.json
```

The collection registers a test user if needed, logs in, creates a category and a transaction, exercises every endpoint, and deletes what it created. It can be run repeatedly.

---

## Project structure

```
app/
├── main.py            # App setup: CORS, error handling, routers
├── config.py          # Settings loaded from environment / .env
├── database.py        # Engine, sessions, get_db dependency
├── dependencies.py    # DbSession and CurrentUser dependencies
├── models.py          # SQLAlchemy tables: users, categories, transactions
├── schemas.py         # Pydantic request/response schemas
├── security.py        # Password hashing and JWT helpers
├── login_attempts.py  # Lockout after repeated failed logins
└── routers/           # One file per resource
    ├── auth.py
    ├── users.py
    ├── categories.py
    ├── transactions.py
    └── summary.py
tests/                 # pytest suite
postman/               # Postman collection and environments
.github/workflows/     # CI
vercel.json            # Vercel settings (deployment region)
.python-version        # Python version used by Vercel
pytest.ini             # pytest settings
```

---

## Deployment

The API is deployed at **https://expense-tracker-api-naryamaa.vercel.app**.

| Part | Service | Notes |
|---|---|---|
| API | [Vercel](https://vercel.com) | FastAPI runs as a serverless function, detected automatically from `app/main.py` |
| Database | [Neon](https://neon.com) | Managed PostgreSQL, connected through Neon's connection pooler |

- **Separate database service.** The serverless function has no permanent disk, so a SQLite file would not survive. All data lives in Neon, and the API itself is stateless.
- **Same region.** The function (`sin1`, set in `vercel.json`) and the database both run in Singapore, so every database query stays within one region.
- **Configuration through environment variables.** `SECRET_KEY` and `DATABASE_URL` are set in Vercel's project settings, never in the code. Production uses its own secret key, separate from local development.
- **Continuous deployment.** Every push to `main` deploys automatically; GitHub Actions runs the lint and test checks on the same push.
- **Cold starts.** Neon suspends the database after a few minutes without traffic and wakes it on the next query, so the first request after a quiet period can be slightly slower. `pool_pre_ping` replaces any connection that went stale while it was suspended.
- **Tables** are created automatically on startup with `Base.metadata.create_all`.

To deploy your own copy: create a Neon project, import this repository into Vercel, set `SECRET_KEY` and `DATABASE_URL` (the pooled connection string) as environment variables, and deploy.

---

## Design decisions

- **Normalized schema.** A transaction's type (income or expense) comes from its category instead of being stored twice. Storing it in both tables would be a transitive dependency (3NF violation) and would allow contradictions, such as an "income" transaction in an expense category.
- **Ownership through the category.** Categories store their owner; transactions are owned through their category. Every transaction query joins through the category and filters by the current user, and that rule lives in one shared query function.
- **404 for other users' data, not 403.** Returning 403 would confirm that a record exists. Returning 404 reveals nothing.
- **Separate schemas for input and output.** `...Create`, `...Update`, and `...Response` schemas control exactly what comes in and goes out. The user response has no password field at all, so a hash can never leak by accident.
- **No N+1 queries.** Transaction lists load their categories with `selectinload`: two queries in total, regardless of how many transactions are returned.
- **Aggregation in the database.** The summary uses `SUM`, `COUNT`, and `GROUP BY` in SQL instead of loading every transaction into Python.

## Security

- Passwords hashed with **Argon2** (salted, deliberately slow); never stored or returned in plain text.
- JWTs signed with a secret key loaded from the environment, never committed; expiry enforced on every request.
- **SQL injection** prevented by SQLAlchemy's parameterized queries; no SQL is built from strings.
- Strict input validation with Pydantic (types, lengths, ranges, enums, email format).
- Ids and amounts are capped at PostgreSQL's `INTEGER` limit, so oversized values get a `422` instead of crashing a query with a `500`.
- Validation errors never echo submitted values back, so rejected passwords don't appear in responses or logs.
- Login gives the same error for an unknown email and a wrong password, and takes the same time for both: an unknown email still runs one Argon2 check against a dummy hash, so response timing doesn't reveal which emails have accounts.
- **Brute-force protection**: failed logins are recorded per email in the database, and after 5 failures in 5 minutes that email is locked (`429` with `Retry-After`). Unknown emails are limited the same way. Storing attempts in the database instead of memory keeps the limit consistent across every serverless instance.
- CORS restricted to a configured list of frontend origins.

## Possible improvements

- Database migrations with Alembic instead of `create_all`
- Per-IP rate limiting for all endpoints, not just per-email login limits
- Refresh tokens
- UUIDs instead of sequential ids
