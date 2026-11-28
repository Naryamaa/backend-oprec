from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select

from app.dependencies import DbSession
from app.login_attempts import (
    clear_failed_logins,
    ensure_login_allowed,
    record_failed_login,
)
from app.models import User
from app.schemas import Token, UserCreate, UserResponse
from app.security import (
    DUMMY_PASSWORD_HASH,
    create_access_token,
    hash_password,
    verify_password,
)

router = APIRouter(prefix="/api/v1/auth", tags=["Auth"])


@router.post(
    "/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED
)
def register(payload: UserCreate, db: DbSession):
    """Create an account. Emails are case-insensitive and must be unique."""
    email = payload.email.lower()
    existing = db.scalar(select(User).where(User.email == email))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email is already registered",
        )
    user = User(
        email=email,
        name=payload.name,
        hashed_password=hash_password(payload.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.post(
    "/login",
    response_model=Token,
    responses={
        401: {"description": "Incorrect email or password"},
        429: {"description": "Too many failed attempts; see the Retry-After header"},
    },
)
def login(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: DbSession,
):
    """Log in with form data (username = email) and receive a bearer token.

    After too many failed attempts, the email is locked for a while (429).
    """
    email = form_data.username.lower()
    ensure_login_allowed(db, email)

    user = db.scalar(select(User).where(User.email == email))
    # Always run one password check, even for unknown emails (see DUMMY_PASSWORD_HASH).
    hashed_password = user.hashed_password if user else DUMMY_PASSWORD_HASH
    password_ok = verify_password(form_data.password, hashed_password)
    if user is None or not password_ok:
        record_failed_login(db, email)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    clear_failed_logins(db, email)
    return Token(access_token=create_access_token(user.id))
