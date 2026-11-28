from fastapi import APIRouter

from app.dependencies import CurrentUser
from app.schemas import UserResponse

router = APIRouter(prefix="/api/v1/users", tags=["Users"])


@router.get("/me", response_model=UserResponse)
def read_current_user(current_user: CurrentUser):
    """Return the profile of the logged-in user."""
    return current_user
