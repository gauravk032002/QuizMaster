from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import CORS_ORIGINS
from app.database import initialize_database
from app.routes import router

initialize_database()


def create_app(cors_origins: list[str] | None = None) -> FastAPI:
    """Create and configure the FastAPI application."""
    application = FastAPI(title="QuizMaster API")
    application.add_middleware(
        CORSMiddleware,
        allow_origins=CORS_ORIGINS if cors_origins is None else cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    application.include_router(router)
    return application


app = create_app()
