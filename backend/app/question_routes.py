from fastapi import APIRouter, Depends, HTTPException, Path, status
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.dependencies import require_admin
from app.models import Option, Question, Quiz, QuizAttempt, User, UserAnswer
from app.schemas import (
    QuestionManagementRequest,
    QuestionManagementResponse,
    QuestionOptionResponse,
)


question_router = APIRouter(tags=["Question Management"])


def _question_response(question: Question) -> dict:
    return {
        "id": question.id,
        "quiz_id": question.quiz_id,
        "question_text": question.question_text,
        "points": question.points,
        "question_order": question.question_order,
        "explanation": question.explanation,
        "correct_option_id": question.correct_option_id,
        "options": [
            {
                "id": option.id,
                "option_text": option.option_text,
                "option_order": option.option_order,
            }
            for option in sorted(question.options, key=lambda item: item.option_order)
        ],
    }


def _validate_option_selection(data: QuestionManagementRequest) -> None:
    option_orders = {option.option_order for option in data.options}
    if data.correct_option_order not in option_orders:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="The correct option must match one of the supplied option orders.",
        )


def _ensure_quiz_unlocked(question: Question, db: Session) -> Quiz:
    quiz = db.get(Quiz, question.quiz_id)
    if quiz is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Quiz not found.",
        )

    if quiz.publication_status == "published":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Questions in published quizzes cannot be changed.",
        )
    return quiz


def _ensure_editable(question: Question, db: Session) -> None:
    quiz = _ensure_quiz_unlocked(question, db)

    has_attempt = db.scalar(
        select(QuizAttempt.id).where(QuizAttempt.quiz_id == quiz.id).limit(1)
    )
    has_answer = db.scalar(
        select(UserAnswer.id).where(UserAnswer.question_id == question.id).limit(1)
    )
    if has_attempt is not None or has_answer is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Questions with existing attempts or answers cannot be changed.",
        )


def _is_explanation_only_change(
    question: Question,
    question_data: QuestionManagementRequest,
) -> bool:
    question_order = (
        question.question_order
        if question_data.question_order is None
        else question_data.question_order
    )
    existing_options = [
        (option.option_order, option.option_text)
        for option in sorted(question.options, key=lambda item: item.option_order)
    ]
    incoming_options = [
        (option.option_order, option.option_text)
        for option in sorted(question_data.options, key=lambda item: item.option_order)
    ]
    existing_correct_order = next(
        (
            option.option_order
            for option in question.options
            if option.id == question.correct_option_id
        ),
        None,
    )
    return (
        question_data.question_text == question.question_text
        and question_data.points == question.points
        and question_order == question.question_order
        and incoming_options == existing_options
        and question_data.correct_option_order == existing_correct_order
    )


@question_router.get(
    "/admin/quizzes/{quiz_id}/questions",
    response_model=list[QuestionManagementResponse],
)
def get_admin_quiz_questions(
    quiz_id: int = Path(..., ge=1),
    current_admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Return all questions, including correct options, for an administrator."""
    if db.get(Quiz, quiz_id) is None:
        raise HTTPException(status_code=404, detail="Quiz not found.")

    questions = db.scalars(
        select(Question)
        .options(selectinload(Question.options))
        .where(Question.quiz_id == quiz_id)
        .order_by(Question.question_order, Question.id)
    ).all()
    return [_question_response(question) for question in questions]


@question_router.post(
    "/quizzes/{quiz_id}/questions",
    response_model=QuestionManagementResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_question(
    question_data: QuestionManagementRequest,
    quiz_id: int = Path(..., ge=1),
    current_admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Add a question and its options to an unpublished quiz."""
    _validate_option_selection(question_data)

    quiz = db.get(Quiz, quiz_id)
    if quiz is None:
        raise HTTPException(status_code=404, detail="Quiz not found.")
    if quiz.publication_status == "published":
        raise HTTPException(
            status_code=409,
            detail="Questions cannot be added to a published quiz.",
        )

    if question_data.question_order is None:
        largest_order = db.scalar(
            select(func.max(Question.question_order)).where(Question.quiz_id == quiz.id)
        ) or 0
        question_order = largest_order + 1
    else:
        question_order = question_data.question_order
        duplicate = db.scalar(
            select(Question.id).where(
                Question.quiz_id == quiz.id,
                Question.question_order == question_order,
            )
        )
        if duplicate is not None:
            raise HTTPException(
                status_code=409,
                detail="That question order is already in use for this quiz.",
            )

    try:
        question = Question(
            quiz_id=quiz.id,
            question_text=question_data.question_text,
            points=question_data.points,
            question_order=question_order,
            explanation=question_data.explanation,
        )
        db.add(question)
        db.flush()

        option_by_order = {}
        for option_data in question_data.options:
            option = Option(
                question_id=question.id,
                option_text=option_data.option_text,
                option_order=option_data.option_order,
            )
            db.add(option)
            option_by_order[option_data.option_order] = option
        db.flush()

        question.correct_option_id = option_by_order[
            question_data.correct_option_order
        ].id
        db.commit()
        db.refresh(question)
        return _question_response(question)
    except HTTPException:
        db.rollback()
        raise
    except (IntegrityError, ValueError, KeyError):
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="The question and options could not be created.",
        )


@question_router.put(
    "/questions/{question_id}",
    response_model=QuestionManagementResponse,
)
def update_question(
    question_data: QuestionManagementRequest,
    question_id: int = Path(..., ge=1),
    current_admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Update an eligible question or only the explanation if attempts exist."""
    _validate_option_selection(question_data)
    question = db.scalar(
        select(Question)
        .options(selectinload(Question.options))
        .where(Question.id == question_id)
    )
    if question is None:
        raise HTTPException(status_code=404, detail="Question not found.")

    if _is_explanation_only_change(question, question_data):
        _ensure_quiz_unlocked(question, db)
        question.explanation = question_data.explanation
        db.commit()
        db.refresh(question)
        return _question_response(question)

    _ensure_editable(question, db)

    if question_data.question_order is None:
        question_order = question.question_order
    else:
        question_order = question_data.question_order
        duplicate = db.scalar(
            select(Question.id).where(
                Question.quiz_id == question.quiz_id,
                Question.question_order == question_order,
                Question.id != question.id,
            )
        )
        if duplicate is not None:
            raise HTTPException(
                status_code=409,
                detail="That question order is already in use for this quiz.",
            )

    try:
        question.correct_option_id = None
        db.flush()
        db.execute(delete(Option).where(Option.question_id == question.id))
        db.flush()

        question.question_text = question_data.question_text
        question.points = question_data.points
        question.question_order = question_order
        question.explanation = question_data.explanation

        option_by_order = {}
        for option_data in question_data.options:
            option = Option(
                question_id=question.id,
                option_text=option_data.option_text,
                option_order=option_data.option_order,
            )
            db.add(option)
            option_by_order[option_data.option_order] = option
        db.flush()
        question.correct_option_id = option_by_order[
            question_data.correct_option_order
        ].id
        db.commit()
        db.refresh(question)
        return _question_response(question)
    except HTTPException:
        db.rollback()
        raise
    except (IntegrityError, ValueError, KeyError):
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="The question and options could not be updated.",
        )


@question_router.delete(
    "/questions/{question_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_question(
    question_id: int = Path(..., ge=1),
    current_admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Delete an eligible question and its options."""
    question = db.get(Question, question_id)
    if question is None:
        raise HTTPException(status_code=404, detail="Question not found.")
    _ensure_editable(question, db)

    try:
        question.correct_option_id = None
        db.flush()
        db.execute(delete(Option).where(Option.question_id == question.id))
        db.execute(delete(Question).where(Question.id == question.id))
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="The question could not be deleted because related records exist.",
        )

    return None
