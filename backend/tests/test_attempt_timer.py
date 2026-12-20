from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from app.database import get_db
from app.models import QuizAttempt
from main import app


def _login_and_get_token(client: TestClient, email: str, password: str) -> str:
    response = client.post(
        "/auth/login",
        json={"email": email, "password": password},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def _create_timed_quiz(client: TestClient, time_limit_seconds: int = 60) -> tuple[int, dict]:
    admin_token = _login_and_get_token(client, "admin@example.com", "AdminPass123!")
    headers = {"Authorization": f"Bearer {admin_token}"}

    category = client.post(
        "/categories",
        json={"name": "Timed Quizzes"},
        headers=headers,
    )
    assert category.status_code == 201

    quiz = client.post(
        "/quizzes",
        json={
            "category_id": category.json()["id"],
            "title": "Timed Science Quiz",
            "difficulty": "easy",
            "time_limit_seconds": time_limit_seconds,
        },
        headers=headers,
    )
    assert quiz.status_code == 201
    quiz_id = quiz.json()["id"]

    question = client.post(
        f"/quizzes/{quiz_id}/questions",
        json={
            "question_text": "Boiling point of water in Celsius?",
            "points": 2,
            "question_order": 1,
            "options": [
                {"option_text": "100", "option_order": 1},
                {"option_text": "90", "option_order": 2},
            ],
            "correct_option_order": 1,
        },
        headers=headers,
    )
    assert question.status_code == 201

    publish = client.post(f"/quizzes/{quiz_id}/publish", headers=headers)
    assert publish.status_code == 200
    return quiz_id, question.json()


def _set_attempt_started_at(attempt_id: int, started_at: datetime) -> None:
    db_gen = app.dependency_overrides[get_db]()
    db = next(db_gen)
    try:
        attempt = db.get(QuizAttempt, attempt_id)
        assert attempt is not None
        attempt.started_at = started_at
        db.commit()
    finally:
        db_gen.close()


def test_submission_within_time_limit_succeeds(test_client: TestClient):
    quiz_id, question = _create_timed_quiz(test_client, time_limit_seconds=60)
    user_token = _login_and_get_token(test_client, "user@example.com", "UserPass123!")
    headers = {"Authorization": f"Bearer {user_token}"}

    attempt = test_client.post(f"/quizzes/{quiz_id}/attempts", headers=headers)
    assert attempt.status_code == 201
    attempt_id = attempt.json()["id"]

    submit = test_client.post(
        f"/attempts/{attempt_id}/answers",
        json={
            "answers": [
                {
                    "question_id": question["id"],
                    "selected_option_id": question["correct_option_id"],
                }
            ]
        },
        headers=headers,
    )
    assert submit.status_code == 200
    assert submit.json()["score"] == 2
    assert submit.json()["status"] == "completed"


def test_refresh_uses_original_start_time_not_fresh_countdown(test_client: TestClient):
    quiz_id, _ = _create_timed_quiz(test_client, time_limit_seconds=60)
    user_token = _login_and_get_token(test_client, "user@example.com", "UserPass123!")
    headers = {"Authorization": f"Bearer {user_token}"}

    attempt_id = test_client.post(
        f"/quizzes/{quiz_id}/attempts",
        headers=headers,
    ).json()["id"]

    # Simulate 30 seconds having elapsed since the attempt started.
    _set_attempt_started_at(attempt_id, datetime.now(timezone.utc) - timedelta(seconds=30))

    refreshed = test_client.get(f"/attempts/{attempt_id}", headers=headers)
    assert refreshed.status_code == 200
    data = refreshed.json()
    assert data["time_limit_seconds"] == 60
    assert 25 <= data["remaining_seconds"] <= 30
    assert data["is_expired"] is False

    # Simulate 65 seconds elapsed (past the 60s deadline).
    _set_attempt_started_at(attempt_id, datetime.now(timezone.utc) - timedelta(seconds=65))
    expired_refresh = test_client.get(f"/attempts/{attempt_id}", headers=headers)
    assert expired_refresh.status_code == 200
    assert expired_refresh.json()["remaining_seconds"] == 0
    assert expired_refresh.json()["is_expired"] is True


def test_submission_after_deadline_or_direct_api_bypass_is_rejected(
    test_client: TestClient,
):
    quiz_id, question = _create_timed_quiz(test_client, time_limit_seconds=60)
    user_token = _login_and_get_token(test_client, "user@example.com", "UserPass123!")
    headers = {"Authorization": f"Bearer {user_token}"}

    attempt_id = test_client.post(
        f"/quizzes/{quiz_id}/attempts",
        headers=headers,
    ).json()["id"]

    # Simulate deadline already passed by 5 seconds.
    _set_attempt_started_at(attempt_id, datetime.now(timezone.utc) - timedelta(seconds=65))

    late_submit = test_client.post(
        f"/attempts/{attempt_id}/answers",
        json={
            "answers": [
                {
                    "question_id": question["id"],
                    "selected_option_id": question["correct_option_id"],
                }
            ]
        },
        headers=headers,
    )
    assert late_submit.status_code == 409
    assert "expired" in late_submit.json()["detail"].lower()

    # Attempt must remain uncompleted with no score recorded.
    result = test_client.get(f"/attempts/{attempt_id}/result", headers=headers).json()
    assert result["status"] == "in_progress"
    assert result["score"] is None
    assert result["answered_questions"] == 0
