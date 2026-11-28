"""Limit password guessing by temporarily locking emails after failed logins.

Failed attempts are stored in the database, not in memory, so the limit holds
across every running instance of the app (on Vercel, several can run at once).
"""

from datetime import datetime, timedelta
from math import ceil

from fastapi import HTTPException, status
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.config import settings
from app.models import LoginAttempt, utc_now
from app.schemas import assume_utc


def _lockout_window() -> timedelta:
    return timedelta(minutes=settings.login_lockout_minutes)


def _window_start() -> datetime:
    return utc_now() - _lockout_window()


def ensure_login_allowed(db: Session, email: str) -> None:
    """Raise 429 if this email has too many failed logins in the current window."""
    recent_failures = db.scalars(
        select(LoginAttempt.attempted_at)
        .where(
            LoginAttempt.email == email,
            LoginAttempt.attempted_at >= _window_start(),
        )
        .order_by(LoginAttempt.attempted_at)
    ).all()
    if len(recent_failures) < settings.login_max_attempts:
        return

    # Login is allowed again once enough failures have aged out of the window.
    deciding_failure = recent_failures[-settings.login_max_attempts]
    unlock_at = assume_utc(deciding_failure) + _lockout_window()
    retry_after = max(1, ceil((unlock_at - utc_now()).total_seconds()))
    raise HTTPException(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        detail="Too many failed login attempts. Try again later.",
        headers={"Retry-After": str(retry_after)},
    )


def record_failed_login(db: Session, email: str) -> None:
    """Store a failed attempt and drop this email's attempts that are too old to matter."""
    db.execute(
        delete(LoginAttempt).where(
            LoginAttempt.email == email,
            LoginAttempt.attempted_at < _window_start(),
        )
    )
    db.add(LoginAttempt(email=email))
    db.commit()


def clear_failed_logins(db: Session, email: str) -> None:
    """Forget an email's failed attempts after a successful login."""
    db.execute(delete(LoginAttempt).where(LoginAttempt.email == email))
    db.commit()
