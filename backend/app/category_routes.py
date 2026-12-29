from fastapi import APIRouter, Depends, HTTPException, Path, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_admin
from app.models import Category, Quiz, User
from app.schemas import CategoryCreate, CategoryResponse, CategoryUpdate


category_router = APIRouter(prefix="/categories", tags=["Categories"])


@category_router.get("", response_model=list[CategoryResponse])
def get_categories(db: Session = Depends(get_db)):
    """Return all categories in ID order."""
    statement = select(Category).order_by(Category.id)
    return db.scalars(statement).all()


@category_router.get("/{category_id}", response_model=CategoryResponse)
def get_category(
    category_id: int = Path(..., ge=1),
    db: Session = Depends(get_db),
):
    """Return one category or a not-found error."""
    category = db.get(Category, category_id)
    if category is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Category not found.",
        )
    return category


@category_router.post(
    "",
    response_model=CategoryResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_category(
    category_data: CategoryCreate,
    current_admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Create a category for an authenticated administrator."""
    category = Category(
        name=category_data.name,
        description=category_data.description,
    )
    db.add(category)

    try:
        db.commit()
        db.refresh(category)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A category with this name already exists.",
        )

    return category


@category_router.put("/{category_id}", response_model=CategoryResponse)
def update_category(
    category_data: CategoryUpdate,
    category_id: int = Path(..., ge=1),
    current_admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Update a category for an authenticated administrator."""
    category = db.get(Category, category_id)
    if category is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Category not found.",
        )

    duplicate = db.scalar(
        select(Category.id)
        .where(Category.name == category_data.name, Category.id != category.id)
        .limit(1)
    )
    if duplicate is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A category with this name already exists.",
        )

    category.name = category_data.name
    category.description = category_data.description

    try:
        db.commit()
        db.refresh(category)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A category with this name already exists.",
        )

    return category


@category_router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_category(
    category_id: int = Path(..., ge=1),
    current_admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Delete a category only when no quizzes are associated with it."""
    category = db.get(Category, category_id)
    if category is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Category not found.",
        )

    has_quiz = db.scalar(
        select(Quiz.id)
        .where(Quiz.category_id == category.id)
        .limit(1)
    )
    if has_quiz is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Category cannot be deleted because it has associated quizzes.",
        )

    try:
        db.delete(category)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Category cannot be deleted because it has associated quizzes.",
        )

    return None

