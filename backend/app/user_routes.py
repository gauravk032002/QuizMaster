from fastapi import APIRouter, Depends

from app.dependencies import get_current_user
from app.models import User
from app.schemas import UserProfileResponse


user_router = APIRouter(prefix="/users", tags=["Users"])


@user_router.get("/me", response_model=UserProfileResponse)
def get_current_user_profile(current_user: User = Depends(get_current_user)):
    """Return the safe profile fields for the authenticated user."""
    return current_user
