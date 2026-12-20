from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    event,
)
from sqlalchemy.orm import Session, relationship

from app.database import Base


def utc_now() -> datetime:
    """Return the current timezone-aware UTC datetime."""
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False, default="")
    email = Column(String(255), nullable=False, unique=True, index=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False, default="user")
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, nullable=False, default=utc_now)
    updated_at = Column(
        DateTime,
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    created_quizzes = relationship("Quiz", back_populates="creator")
    quiz_attempts = relationship("QuizAttempt", back_populates="user")

    __table_args__ = (
        CheckConstraint("role IN ('user', 'admin')", name="ck_users_role"),
    )


class Category(Base):
    __tablename__ = "categories"

    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False, unique=True)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime, nullable=False, default=utc_now)

    quizzes = relationship("Quiz", back_populates="category")


class Quiz(Base):
    __tablename__ = "quizzes"

    id = Column(Integer, primary_key=True)
    category_id = Column(
        Integer,
        ForeignKey("categories.id", ondelete="RESTRICT"),
        nullable=False,
    )
    created_by = Column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    difficulty = Column(String(20), nullable=False)
    time_limit_seconds = Column(Integer, nullable=True)
    publication_status = Column(String(20), nullable=False, default="draft")
    created_at = Column(DateTime, nullable=False, default=utc_now)
    updated_at = Column(
        DateTime,
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )
    published_at = Column(DateTime, nullable=True)

    category = relationship("Category", back_populates="quizzes")
    creator = relationship("User", back_populates="created_quizzes")
    questions = relationship(
        "Question",
        back_populates="quiz",
        cascade="all, delete-orphan",
    )
    attempts = relationship("QuizAttempt", back_populates="quiz")

    __table_args__ = (
        CheckConstraint(
            "difficulty IN ('easy', 'medium', 'hard')",
            name="ck_quizzes_difficulty",
        ),
        CheckConstraint(
            "publication_status IN ('draft', 'published', 'archived')",
            name="ck_quizzes_publication_status",
        ),
        CheckConstraint(
            "time_limit_seconds IS NULL OR time_limit_seconds > 0",
            name="ck_quizzes_time_limit",
        ),
        Index("ix_quizzes_category_id", "category_id"),
        Index("ix_quizzes_publication_status", "publication_status"),
        Index("ix_quizzes_difficulty", "difficulty"),
    )


class Question(Base):
    __tablename__ = "questions"

    id = Column(Integer, primary_key=True)
    quiz_id = Column(
        Integer,
        ForeignKey("quizzes.id", ondelete="CASCADE"),
        nullable=False,
    )
    question_text = Column(Text, nullable=False)
    question_order = Column(Integer, nullable=False)
    points = Column(Integer, nullable=False, default=1)
    explanation = Column(Text, nullable=True)
    correct_option_id = Column(
        Integer,
        ForeignKey("options.id", ondelete="RESTRICT"),
        nullable=True,
    )
    created_at = Column(DateTime, nullable=False, default=utc_now)
    updated_at = Column(
        DateTime,
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    quiz = relationship("Quiz", back_populates="questions")
    options = relationship(
        "Option",
        back_populates="question",
        foreign_keys="Option.question_id",
        cascade="all, delete-orphan",
    )
    correct_option = relationship(
        "Option",
        foreign_keys=[correct_option_id],
        post_update=True,
    )
    user_answers = relationship("UserAnswer", back_populates="question")

    __table_args__ = (
        UniqueConstraint(
            "quiz_id",
            "question_order",
            name="uq_questions_quiz_order",
        ),
        CheckConstraint("points > 0", name="ck_questions_points"),
        Index("ix_questions_quiz_id", "quiz_id"),
    )


class Option(Base):
    __tablename__ = "options"

    id = Column(Integer, primary_key=True)
    question_id = Column(
        Integer,
        ForeignKey("questions.id", ondelete="CASCADE"),
        nullable=False,
    )
    option_text = Column(Text, nullable=False)
    option_order = Column(Integer, nullable=False)
    created_at = Column(DateTime, nullable=False, default=utc_now)

    question = relationship(
        "Question",
        back_populates="options",
        foreign_keys=[question_id],
    )
    selected_answers = relationship("UserAnswer", back_populates="selected_option")

    __table_args__ = (
        UniqueConstraint(
            "question_id",
            "option_order",
            name="uq_options_question_order",
        ),
        UniqueConstraint(
            "question_id",
            "option_text",
            name="uq_options_question_text",
        ),
        Index("ix_options_question_id", "question_id"),
    )


class QuizAttempt(Base):
    __tablename__ = "quiz_attempts"

    id = Column(Integer, primary_key=True)
    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    quiz_id = Column(
        Integer,
        ForeignKey("quizzes.id", ondelete="RESTRICT"),
        nullable=False,
    )
    score = Column(Integer, nullable=True)
    percentage = Column(Numeric(5, 2), nullable=True)
    status = Column(String(20), nullable=False, default="in_progress")
    started_at = Column(DateTime, nullable=False, default=utc_now)
    completed_at = Column(DateTime, nullable=True)

    user = relationship("User", back_populates="quiz_attempts")
    quiz = relationship("Quiz", back_populates="attempts")
    answers = relationship(
        "UserAnswer",
        back_populates="attempt",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        CheckConstraint("score IS NULL OR score >= 0", name="ck_attempts_score"),
        CheckConstraint(
            "percentage IS NULL OR (percentage >= 0 AND percentage <= 100)",
            name="ck_attempts_percentage",
        ),
        CheckConstraint(
            "status IN ('in_progress', 'completed', 'abandoned')",
            name="ck_attempts_status",
        ),
        Index("ix_attempts_user_id", "user_id"),
        Index("ix_attempts_quiz_id", "quiz_id"),
        Index("ix_attempts_user_quiz", "user_id", "quiz_id"),
        Index("ix_attempts_status", "status"),
    )


class UserAnswer(Base):
    __tablename__ = "user_answers"

    id = Column(Integer, primary_key=True)
    attempt_id = Column(
        Integer,
        ForeignKey("quiz_attempts.id", ondelete="CASCADE"),
        nullable=False,
    )
    question_id = Column(
        Integer,
        ForeignKey("questions.id", ondelete="RESTRICT"),
        nullable=False,
    )
    selected_option_id = Column(
        Integer,
        ForeignKey("options.id", ondelete="RESTRICT"),
        nullable=True,
    )
    is_correct = Column(Boolean, nullable=False)
    answered_at = Column(DateTime, nullable=False, default=utc_now)

    attempt = relationship("QuizAttempt", back_populates="answers")
    question = relationship("Question", back_populates="user_answers")
    selected_option = relationship("Option", back_populates="selected_answers")

    __table_args__ = (
        UniqueConstraint(
            "attempt_id",
            "question_id",
            name="uq_answers_attempt_question",
        ),
        Index("ix_answers_attempt_id", "attempt_id"),
        Index("ix_answers_question_id", "question_id"),
        Index("ix_answers_selected_option_id", "selected_option_id"),
    )


@event.listens_for(Session, "before_flush")
def validate_correct_options(session, flush_context, instances):
    """Ensure each question points to one of its own options."""
    for question in session.new.union(session.dirty):
        if not isinstance(question, Question) or question.correct_option_id is None:
            continue

        with session.no_autoflush:
            option = question.correct_option or session.get(
                Option,
                question.correct_option_id,
            )

        if option is None:
            raise ValueError("The correct option does not exist.")

        belongs_to_question = option.question is question or (
            question.id is not None and option.question_id == question.id
        )
        if not belongs_to_question:
            raise ValueError("The correct option must belong to the question.")
