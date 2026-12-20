from fastapi import APIRouter

from app.attempt_routes import attempt_router
from app.auth_routes import auth_router
from app.category_routes import category_router
from app.quiz_routes import quiz_router
from app.question_routes import question_router
from app.user_routes import user_router

router = APIRouter()

router.include_router(category_router)
router.include_router(quiz_router)
router.include_router(question_router)
router.include_router(attempt_router)
router.include_router(auth_router)
router.include_router(user_router)


@router.get("/")
def read_root():
    """Return a simple welcome message for the API root."""
    return {
        "message": "Welcome to QuizMaster API",
        "status": "running",
    }


@router.get("/health")
def health_check():
    """Confirm that the backend is available."""
    return {
        "status": "healthy",
    }
