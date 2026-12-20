import os
from pathlib import Path

from dotenv import load_dotenv


ENV_FILE = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(ENV_FILE)

JWT_SECRET = os.getenv("JWT_SECRET")
if not JWT_SECRET:
    raise RuntimeError("JWT_SECRET must be set in the backend environment.")

JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
JWT_EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES", "30"))

if JWT_EXPIRE_MINUTES <= 0:
    raise RuntimeError("JWT_EXPIRE_MINUTES must be greater than zero.")

DEFAULT_CORS_ORIGINS = ["http://localhost:5173"]


def parse_cors_origins(raw_value: str | None) -> list[str]:
    """Parse comma-separated CORS origins with a safe localhost default."""
    if not raw_value:
        return list(DEFAULT_CORS_ORIGINS)
    origins = [
        origin.strip().rstrip("/")
        for origin in raw_value.split(",")
        if origin.strip()
    ]
    if "*" in origins:
        raise RuntimeError(
            "CORS_ORIGINS cannot contain '*' when credentials are enabled."
        )
    return origins or list(DEFAULT_CORS_ORIGINS)


CORS_ORIGINS = parse_cors_origins(os.getenv("CORS_ORIGINS"))
