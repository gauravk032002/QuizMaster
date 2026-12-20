from fastapi import APIRouter, Depends, HTTPException, Path, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_admin
from app.models import Category, User
from app.schemas import CategoryCreate, CategoryResponse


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

