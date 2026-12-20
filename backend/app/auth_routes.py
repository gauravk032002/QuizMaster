from datetime import datetime, timedelta, timezone

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.config import JWT_ALGORITHM, JWT_EXPIRE_MINUTES, JWT_SECRET
from app.models import User
from app.schemas import (
    AccessTokenResponse,
    UserLoginRequest,
    UserRegistrationRequest,
    UserRegistrationResponse,
)


auth_router = APIRouter(prefix="/auth", tags=["Authentication"])
password_hasher = PasswordHasher()


INVALID_LOGIN = "Invalid email or password."


@auth_router.post("/login", response_model=AccessTokenResponse)
def login_user(
    login: UserLoginRequest,
    db: Session = Depends(get_db),
):
    """Return a short-lived JWT for a valid active user."""
    user = db.scalar(select(User).where(User.email == login.email))

    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=INVALID_LOGIN,
        )

    try:
        password_hasher.verify(user.password_hash, login.password)
    except (InvalidHashError, VerificationError, VerifyMismatchError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=INVALID_LOGIN,
        )

    issued_at = datetime.now(timezone.utc)
    expires_at = issued_at + timedelta(minutes=JWT_EXPIRE_MINUTES)
    token = jwt.encode(
        {
            "sub": str(user.id),
            "role": user.role,
            "iat": issued_at,
            "exp": expires_at,
        },
        JWT_SECRET,
        algorithm=JWT_ALGORITHM,
    )

    return {
        "access_token": token,
        "token_type": "bearer",
    }


@auth_router.post(
    "/register",
    response_model=UserRegistrationResponse,
    status_code=status.HTTP_201_CREATED,
)
def register_user(
    registration: UserRegistrationRequest,
    db: Session = Depends(get_db),
):
    """Register a regular user with an Argon2 password hash."""
    if db.scalar(select(User).where(User.email == registration.email)) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = User(
        name=registration.name,
        email=registration.email,
        password_hash=password_hasher.hash(registration.password),
        role="user",
    )
    db.add(user)

    try:
        db.commit()
        db.refresh(user)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    return user
