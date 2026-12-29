from datetime import datetime
import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class CategoryCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: str | None = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Category name cannot be blank.")
        return value

    @field_validator("description")
    @classmethod
    def normalize_description(cls, value: str | None) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        return stripped or None


class CategoryUpdate(CategoryCreate):
    pass


class CategoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str | None


class QuizCategoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str


class QuizListResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    category: QuizCategoryResponse
    difficulty: str
    time_limit_seconds: int | None


class QuizAdminListResponse(QuizListResponse):
    description: str | None
    publication_status: str
    created_at: datetime


class QuizDetailResponse(QuizListResponse):
    description: str | None


class QuizCreateRequest(BaseModel):
    category_id: int = Field(gt=0)
    title: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    difficulty: Literal["easy", "medium", "hard"]
    time_limit_seconds: int | None = Field(default=None, gt=0)

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Quiz title cannot be blank.")
        return value


class QuizCreateResponse(BaseModel):
    id: int
    category_id: int
    title: str
    description: str | None
    difficulty: str
    time_limit_seconds: int | None
    publication_status: str
    created_at: datetime


class QuestionOptionResponse(BaseModel):
    id: int
    option_text: str
    option_order: int


class QuestionResponse(BaseModel):
    id: int
    question_text: str
    points: int
    question_order: int
    options: list[QuestionOptionResponse]


class QuestionOptionRequest(BaseModel):
    option_text: str = Field(min_length=1, max_length=1000)
    option_order: int = Field(gt=0)

    @field_validator("option_text")
    @classmethod
    def validate_option_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Option text cannot be blank.")
        return value


class QuestionManagementRequest(BaseModel):
    question_text: str = Field(min_length=1, max_length=5000)
    points: int = Field(default=1, gt=0)
    question_order: int | None = Field(default=None, gt=0)
    explanation: str | None = Field(default=None, max_length=2000)
    options: list[QuestionOptionRequest] = Field(min_length=2)
    correct_option_order: int = Field(gt=0)

    @field_validator("question_text")
    @classmethod
    def validate_question_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Question text cannot be blank.")
        return value

    @field_validator("explanation")
    @classmethod
    def normalize_explanation(cls, value: str | None) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        return stripped or None

    @field_validator("options")
    @classmethod
    def validate_unique_option_orders(cls, value: list[QuestionOptionRequest]):
        orders = [option.option_order for option in value]
        if len(orders) != len(set(orders)):
            raise ValueError("Option orders must be unique.")
        return value


class QuestionManagementResponse(BaseModel):
    id: int
    quiz_id: int
    question_text: str
    points: int
    question_order: int
    explanation: str | None
    correct_option_id: int
    options: list[QuestionOptionResponse]


class AttemptStartResponse(BaseModel):
    id: int
    user_id: int
    quiz_id: int
    status: str
    started_at: datetime


class AttemptDetailResponse(BaseModel):
    id: int
    user_id: int
    quiz_id: int
    status: str
    started_at: datetime
    time_limit_seconds: int | None
    expires_at: datetime | None
    remaining_seconds: int | None
    is_expired: bool


class AnswerSelection(BaseModel):
    question_id: int = Field(gt=0)
    selected_option_id: int = Field(gt=0)


class AttemptSubmissionRequest(BaseModel):
    answers: list[AnswerSelection] = Field(min_length=1)


class AttemptSubmissionResponse(BaseModel):
    id: int
    user_id: int
    quiz_id: int
    score: int
    percentage: float
    status: str
    answers_submitted: int
    started_at: datetime
    completed_at: datetime


class AttemptQuestionReviewResponse(BaseModel):
    question_id: int
    question_text: str
    selected_answer_text: str | None
    correct_answer_text: str
    is_correct: bool
    explanation: str | None
    points: int


class AttemptResultResponse(BaseModel):
    attempt_id: int
    quiz_title: str
    total_questions: int
    answered_questions: int
    unanswered_questions: int
    correct_answers: int | None
    incorrect_answers: int | None
    score: int | None
    maximum_possible_score: int
    percentage: float | None
    status: str
    question_reviews: list[AttemptQuestionReviewResponse] | None = None


class AttemptHistoryResponse(BaseModel):
    attempt_id: int
    quiz_id: int
    quiz_title: str
    score: int | None
    maximum_possible_score: int
    percentage: float | None
    status: str
    started_at: datetime
    completed_at: datetime | None


class UserRegistrationRequest(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Name cannot be blank.")
        return value

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        value = value.strip().lower()
        if not EMAIL_PATTERN.fullmatch(value):
            raise ValueError("Enter a valid email address.")
        return value


class UserRegistrationResponse(BaseModel):
    id: int
    name: str
    email: str
    role: str
    created_at: datetime


class UserProfileResponse(BaseModel):
    id: int
    name: str
    email: str
    role: str


class UserLoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_login_email(cls, value: str) -> str:
        value = value.strip().lower()
        if not EMAIL_PATTERN.fullmatch(value):
            raise ValueError("Enter a valid email address.")
        return value


class AccessTokenResponse(BaseModel):
    access_token: str
    token_type: str
