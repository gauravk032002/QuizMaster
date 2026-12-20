from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Path, status
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.dependencies import require_admin
from app.models import Category, Option, Question, Quiz, QuizAttempt, User
from app.schemas import (
    QuestionResponse,
    QuizCreateRequest,
    QuizCreateResponse,
    QuizAdminListResponse,
    QuizDetailResponse,
    QuizListResponse,
)


quiz_router = APIRouter(prefix="/quizzes", tags=["Quizzes"])


@quiz_router.get("/admin", response_model=list[QuizAdminListResponse])
def get_admin_quizzes(
    current_admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Return all quizzes, including drafts, for authenticated administrators."""
    statement = (
        select(Quiz)
        .options(selectinload(Quiz.category))
        .order_by(Quiz.id.desc())
    )
    return db.scalars(statement).all()


@quiz_router.post(
    "",
    response_model=QuizCreateResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_quiz(
    quiz_data: QuizCreateRequest,
    current_admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Create a draft quiz for an authenticated administrator."""
    category = db.get(Category, quiz_data.category_id)
    if category is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Category not found.",
        )

    quiz = Quiz(
        category_id=category.id,
        created_by=current_admin.id,
        title=quiz_data.title,
        description=quiz_data.description,
        difficulty=quiz_data.difficulty,
        time_limit_seconds=quiz_data.time_limit_seconds,
        publication_status="draft",
    )
    db.add(quiz)
    db.commit()
    db.refresh(quiz)
    return quiz


@quiz_router.put("/{quiz_id}", response_model=QuizCreateResponse)
def update_quiz(
    quiz_data: QuizCreateRequest,
    quiz_id: int = Path(..., ge=1),
    current_admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Update editable quiz fields for an authenticated administrator."""
    quiz = db.get(Quiz, quiz_id)
    if quiz is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Quiz not found.",
        )

    category = db.get(Category, quiz_data.category_id)
    if category is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Category not found.",
        )

    quiz.category_id = category.id
    quiz.title = quiz_data.title
    quiz.description = quiz_data.description
    quiz.difficulty = quiz_data.difficulty
    quiz.time_limit_seconds = quiz_data.time_limit_seconds

    try:
        db.commit()
        db.refresh(quiz)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The quiz could not be updated.",
        )

    return quiz


@quiz_router.delete("/{quiz_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_quiz(
    quiz_id: int = Path(..., ge=1),
    current_admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Delete a quiz only when it has no attempts."""
    quiz = db.get(Quiz, quiz_id)
    if quiz is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Quiz not found.",
        )

    has_attempt = db.scalar(
        select(QuizAttempt.id)
        .where(QuizAttempt.quiz_id == quiz.id)
        .limit(1)
    )
    if has_attempt is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Quiz cannot be deleted because it has existing attempts.",
        )

    try:
        questions = db.scalars(
            select(Question).where(Question.quiz_id == quiz.id)
        ).all()
        question_ids = [question.id for question in questions]

        for question in questions:
            question.correct_option_id = None
        db.flush()

        if question_ids:
            db.execute(delete(Option).where(Option.question_id.in_(question_ids)))
            db.execute(delete(Question).where(Question.id.in_(question_ids)))

        db.delete(quiz)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Quiz could not be deleted because related records exist.",
        )

    return None


@quiz_router.post("/{quiz_id}/publish", response_model=QuizCreateResponse)
def publish_quiz(
    quiz_id: int = Path(..., ge=1),
    current_admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Publish a quiz after validating all of its questions and options."""
    quiz = db.get(Quiz, quiz_id)
    if quiz is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Quiz not found.",
        )

    questions = db.scalars(
        select(Question).where(Question.quiz_id == quiz.id)
    ).all()
    if not questions:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="A quiz must have at least one question before publishing.",
        )

    for question in questions:
        options = db.scalars(
            select(Option).where(Option.question_id == question.id)
        ).all()
        option_ids = {option.id for option in options}
        if len(options) < 2:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Every question must have at least two options.",
            )
        if any(not option.option_text.strip() for option in options):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Every option must contain answer text.",
            )
        if question.correct_option_id is None or question.correct_option_id not in option_ids:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Every question must have a valid correct option.",
            )

    try:
        quiz.publication_status = "published"
        quiz.published_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(quiz)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The quiz could not be published.",
        )

    return quiz


@quiz_router.post("/{quiz_id}/unpublish", response_model=QuizCreateResponse)
def unpublish_quiz(
    quiz_id: int = Path(..., ge=1),
    current_admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Return a quiz to draft status for an authenticated administrator."""
    quiz = db.get(Quiz, quiz_id)
    if quiz is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Quiz not found.",
        )

    try:
        quiz.publication_status = "draft"
        quiz.published_at = None
        db.commit()
        db.refresh(quiz)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The quiz could not be unpublished.",
        )

    return quiz


@quiz_router.get("", response_model=list[QuizListResponse])
def get_published_quizzes(
    category_id: int | None = Query(default=None, ge=1),
    db: Session = Depends(get_db),
):
    """Return published quizzes, optionally filtered by category."""
    statement = (
        select(Quiz)
        .options(selectinload(Quiz.category))
        .where(Quiz.publication_status == "published")
        .order_by(Quiz.id)
    )

    if category_id is not None:
        statement = statement.where(Quiz.category_id == category_id)

    return db.scalars(statement).all()


@quiz_router.get("/{quiz_id}", response_model=QuizDetailResponse)
def get_published_quiz(
    quiz_id: int = Path(..., ge=1),
    db: Session = Depends(get_db),
):
    """Return one published quiz or a not-found error."""
    statement = (
        select(Quiz)
        .options(selectinload(Quiz.category))
        .where(
            Quiz.id == quiz_id,
            Quiz.publication_status == "published",
        )
    )
    quiz = db.scalars(statement).first()

    if quiz is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Published quiz not found.",
        )

    return quiz


@quiz_router.get(
    "/{quiz_id}/questions",
    response_model=list[QuestionResponse],
)
def get_published_quiz_questions(
    quiz_id: int = Path(..., ge=1),
    db: Session = Depends(get_db),
):
    """Return ordered questions and options for one published quiz."""
    quiz_statement = select(Quiz.id).where(
        Quiz.id == quiz_id,
        Quiz.publication_status == "published",
    )
    if db.scalar(quiz_statement) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Published quiz not found.",
        )

    questions = db.scalars(
        select(Question)
        .where(Question.quiz_id == quiz_id)
        .order_by(Question.question_order, Question.id)
    ).all()

    if not questions:
        return []

    question_ids = [question.id for question in questions]
    options = db.scalars(
        select(Option)
        .where(Option.question_id.in_(question_ids))
        .order_by(Option.question_id, Option.option_order, Option.id)
    ).all()

    options_by_question = {question_id: [] for question_id in question_ids}
    for option in options:
        options_by_question[option.question_id].append(
            {
                "id": option.id,
                "option_text": option.option_text,
                "option_order": option.option_order,
            }
        )

    return [
        {
            "id": question.id,
            "question_text": question.question_text,
            "points": question.points,
            "question_order": question.question_order,
            "options": options_by_question[question.id],
        }
        for question in questions
    ]
