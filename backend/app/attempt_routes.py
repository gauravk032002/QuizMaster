from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Path, Query, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.dependencies import get_current_user
from app.models import Option, Question, Quiz, QuizAttempt, User, UserAnswer
from app.schemas import (
    AttemptDetailResponse,
    AttemptStartResponse,
    AttemptResultResponse,
    AttemptHistoryResponse,
    AttemptSubmissionRequest,
    AttemptSubmissionResponse,
)


attempt_router = APIRouter(tags=["Quiz Attempts"])


def _as_utc(value: datetime) -> datetime:
    return value if value.tzinfo is not None else value.replace(tzinfo=timezone.utc)


def _calculate_attempt_timing(
    attempt: QuizAttempt,
    time_limit_seconds: int | None,
    now: datetime | None = None,
) -> tuple[datetime | None, int | None, bool]:
    if time_limit_seconds is None:
        return None, None, False
    started_at = _as_utc(attempt.started_at)
    current_time = _as_utc(now) if now is not None else datetime.now(timezone.utc)
    expires_at = started_at + timedelta(seconds=time_limit_seconds)
    seconds_left = int((expires_at - current_time).total_seconds())
    remaining_seconds = max(0, seconds_left)
    is_expired = current_time > expires_at
    return expires_at, remaining_seconds, is_expired


@attempt_router.get(
    "/users/me/attempts",
    response_model=list[AttemptHistoryResponse],
)
def get_my_attempt_history(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return paginated attempts belonging only to the authenticated user."""
    attempts = db.scalars(
        select(QuizAttempt)
        .options(selectinload(QuizAttempt.quiz))
        .where(QuizAttempt.user_id == current_user.id)
        .order_by(QuizAttempt.started_at.desc(), QuizAttempt.id.desc())
        .offset(offset)
        .limit(limit)
    ).all()

    if not attempts:
        return []

    quiz_ids = {attempt.quiz_id for attempt in attempts}
    maximum_scores = dict(
        db.execute(
            select(
                Question.quiz_id,
                func.coalesce(func.sum(Question.points), 0),
            )
            .where(Question.quiz_id.in_(quiz_ids))
            .group_by(Question.quiz_id)
        ).all()
    )

    return [
        {
            "attempt_id": attempt.id,
            "quiz_id": attempt.quiz_id,
            "quiz_title": attempt.quiz.title,
            "score": attempt.score,
            "maximum_possible_score": int(maximum_scores.get(attempt.quiz_id, 0)),
            "percentage": (
                float(attempt.percentage)
                if attempt.percentage is not None
                else None
            ),
            "status": attempt.status,
            "started_at": attempt.started_at,
            "completed_at": attempt.completed_at,
        }
        for attempt in attempts
    ]


@attempt_router.get(
    "/attempts/{attempt_id}/result",
    response_model=AttemptResultResponse,
)
def get_attempt_result(
    attempt_id: int = Path(..., ge=1),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return an attempt result for the authenticated user."""
    attempt = db.get(QuizAttempt, attempt_id)
    if attempt is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Quiz attempt not found.",
        )

    if attempt.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This attempt does not belong to the supplied user.",
        )

    quiz = db.get(Quiz, attempt.quiz_id)
    if quiz is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Quiz not found.",
        )

    total_questions = db.scalar(
        select(func.count(Question.id)).where(Question.quiz_id == quiz.id)
    ) or 0
    maximum_possible_score = db.scalar(
        select(func.coalesce(func.sum(Question.points), 0)).where(
            Question.quiz_id == quiz.id
        )
    ) or 0
    answered_questions = db.scalar(
        select(func.count(UserAnswer.id)).where(
            UserAnswer.attempt_id == attempt.id
        )
    ) or 0

    result = {
        "attempt_id": attempt.id,
        "quiz_title": quiz.title,
        "total_questions": total_questions,
        "answered_questions": answered_questions,
        "unanswered_questions": max(total_questions - answered_questions, 0),
        "correct_answers": None,
        "incorrect_answers": None,
        "score": None,
        "maximum_possible_score": maximum_possible_score,
        "percentage": None,
        "status": attempt.status,
        "question_reviews": None,
    }

    if attempt.status == "completed":
        correct_answers = db.scalar(
            select(func.count(UserAnswer.id)).where(
                UserAnswer.attempt_id == attempt.id,
                UserAnswer.is_correct.is_(True),
            )
        ) or 0
        questions = db.scalars(
            select(Question)
            .options(selectinload(Question.correct_option))
            .where(Question.quiz_id == quiz.id)
            .order_by(Question.question_order, Question.id)
        ).all()
        user_answers = db.scalars(
            select(UserAnswer)
            .options(selectinload(UserAnswer.selected_option))
            .where(UserAnswer.attempt_id == attempt.id)
        ).all()
        answers_by_question_id = {
            answer.question_id: answer for answer in user_answers
        }
        question_reviews = [
            {
                "question_id": question.id,
                "question_text": question.question_text,
                "selected_answer_text": (
                    answers_by_question_id[question.id].selected_option.option_text
                    if question.id in answers_by_question_id
                    and answers_by_question_id[question.id].selected_option
                    else None
                ),
                "correct_answer_text": (
                    question.correct_option.option_text
                    if question.correct_option
                    else ""
                ),
                "is_correct": (
                    bool(answers_by_question_id[question.id].is_correct)
                    if question.id in answers_by_question_id
                    else False
                ),
                "explanation": question.explanation,
                "points": question.points,
            }
            for question in questions
        ]
        result.update(
            {
                "correct_answers": correct_answers,
                "incorrect_answers": answered_questions - correct_answers,
                "score": attempt.score,
                "percentage": (
                    float(attempt.percentage)
                    if attempt.percentage is not None
                    else None
                ),
                "question_reviews": question_reviews,
            }
        )

    return result


@attempt_router.post(
    "/quizzes/{quiz_id}/attempts",
    response_model=AttemptStartResponse,
    status_code=status.HTTP_201_CREATED,
)
def start_quiz_attempt(
    quiz_id: int = Path(..., ge=1),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Start an attempt for a published quiz as the authenticated user."""
    try:
        quiz = db.scalar(
            select(Quiz).where(
                Quiz.id == quiz_id,
                Quiz.publication_status == "published",
            )
        )
        if quiz is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Published quiz not found.",
            )

        attempt = QuizAttempt(user_id=current_user.id, quiz_id=quiz.id)
        db.add(attempt)
        db.commit()
        db.refresh(attempt)
        return attempt
    except HTTPException:
        db.rollback()
        raise
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The quiz attempt could not be created.",
        )


@attempt_router.get(
    "/attempts/{attempt_id}",
    response_model=AttemptDetailResponse,
)
def get_attempt_detail(
    attempt_id: int = Path(..., ge=1),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return attempt timing and status for the authenticated owner."""
    attempt = db.get(QuizAttempt, attempt_id)
    if attempt is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Quiz attempt not found.",
        )

    if attempt.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This attempt does not belong to the supplied user.",
        )

    quiz = db.get(Quiz, attempt.quiz_id)
    if quiz is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Quiz not found.",
        )

    expires_at, remaining_seconds, is_expired = _calculate_attempt_timing(
        attempt,
        quiz.time_limit_seconds,
    )
    return {
        "id": attempt.id,
        "user_id": attempt.user_id,
        "quiz_id": attempt.quiz_id,
        "status": attempt.status,
        "started_at": attempt.started_at,
        "time_limit_seconds": quiz.time_limit_seconds,
        "expires_at": expires_at,
        "remaining_seconds": remaining_seconds,
        "is_expired": is_expired,
    }


@attempt_router.post(
    "/attempts/{attempt_id}/answers",
    response_model=AttemptSubmissionResponse,
)
def submit_attempt_answers(
    submission: AttemptSubmissionRequest,
    attempt_id: int = Path(..., ge=1),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Calculate and save answers for an in-progress attempt."""
    try:
        attempt = db.get(QuizAttempt, attempt_id)
        if attempt is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Quiz attempt not found.",
            )

        if attempt.user_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This attempt does not belong to the supplied user.",
            )

        if attempt.status != "in_progress":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Completed attempts cannot be modified.",
            )

        quiz = db.scalar(
            select(Quiz).where(
                Quiz.id == attempt.quiz_id,
                Quiz.publication_status == "published",
            )
        )
        if quiz is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Published quiz not found.",
            )

        _, _, is_expired = _calculate_attempt_timing(
            attempt,
            quiz.time_limit_seconds,
        )
        if is_expired:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Time limit expired. This quiz attempt can no longer be submitted.",
            )

        question_ids = [answer.question_id for answer in submission.answers]
        if len(question_ids) != len(set(question_ids)):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A question cannot be answered twice in one submission.",
            )

        existing_question_ids = set(
            db.scalars(
                select(UserAnswer.question_id).where(
                    UserAnswer.attempt_id == attempt.id,
                    UserAnswer.question_id.in_(question_ids),
                )
            ).all()
        )
        if existing_question_ids:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A question has already been answered in this attempt.",
            )

        quiz_questions = db.scalars(
            select(Question).where(
                Question.quiz_id == quiz.id,
            )
        ).all()
        questions_by_id = {question.id: question for question in quiz_questions}

        missing_question_ids = set(question_ids) - questions_by_id.keys()
        if missing_question_ids:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="One or more questions do not belong to this quiz.",
            )

        option_ids = [answer.selected_option_id for answer in submission.answers]
        options = db.scalars(
            select(Option).where(Option.id.in_(option_ids))
        ).all()
        options_by_id = {option.id: option for option in options}

        score = 0
        total_points = sum(question.points for question in quiz_questions)
        for answer in submission.answers:
            option = options_by_id.get(answer.selected_option_id)
            if option is None or option.question_id != answer.question_id:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="One or more selected options do not belong to their questions.",
                )

            question = questions_by_id[answer.question_id]
            is_correct = question.correct_option_id == answer.selected_option_id
            if is_correct:
                score += question.points

            db.add(
                UserAnswer(
                    attempt_id=attempt.id,
                    question_id=question.id,
                    selected_option_id=option.id,
                    is_correct=is_correct,
                )
            )

        percentage = round((score / total_points) * 100, 2) if total_points else 0.0
        attempt.score = score
        attempt.percentage = percentage
        attempt.status = "completed"
        attempt.completed_at = datetime.now(timezone.utc)

        db.commit()
        db.refresh(attempt)
        return {
            "id": attempt.id,
            "user_id": attempt.user_id,
            "quiz_id": attempt.quiz_id,
            "score": attempt.score,
            "percentage": float(attempt.percentage),
            "status": attempt.status,
            "answers_submitted": len(submission.answers),
            "started_at": attempt.started_at,
            "completed_at": attempt.completed_at,
        }
    except HTTPException:
        db.rollback()
        raise
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The answers could not be saved.",
        )
