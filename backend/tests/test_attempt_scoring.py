from fastapi.testclient import TestClient


def _login_and_get_token(client: TestClient, email: str, password: str) -> str:
    response = client.post(
        "/auth/login",
        json={"email": email, "password": password},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def _setup_two_question_quiz(client: TestClient) -> tuple[int, list[dict]]:
    """Create and publish a 2-question quiz worth 5 total points (2 + 3)."""
    admin_token = _login_and_get_token(client, "admin@example.com", "AdminPass123!")
    headers = {"Authorization": f"Bearer {admin_token}"}

    category = client.post(
        "/categories",
        json={"name": "General Knowledge"},
        headers=headers,
    )
    assert category.status_code == 201

    quiz = client.post(
        "/quizzes",
        json={
            "category_id": category.json()["id"],
            "title": "Scoring Test Quiz",
            "difficulty": "medium",
        },
        headers=headers,
    )
    assert quiz.status_code == 201
    quiz_id = quiz.json()["id"]

    q1 = client.post(
        f"/quizzes/{quiz_id}/questions",
        json={
            "question_text": "Capital of France?",
            "points": 2,
            "question_order": 1,
            "options": [
                {"option_text": "Paris", "option_order": 1},
                {"option_text": "Rome", "option_order": 2},
            ],
            "correct_option_order": 1,
        },
        headers=headers,
    )
    assert q1.status_code == 201

    q2 = client.post(
        f"/quizzes/{quiz_id}/questions",
        json={
            "question_text": "Largest planet?",
            "points": 3,
            "question_order": 2,
            "options": [
                {"option_text": "Mars", "option_order": 1},
                {"option_text": "Jupiter", "option_order": 2},
            ],
            "correct_option_order": 2,
        },
        headers=headers,
    )
    assert q2.status_code == 201

    publish = client.post(f"/quizzes/{quiz_id}/publish", headers=headers)
    assert publish.status_code == 200

    return quiz_id, [q1.json(), q2.json()]


def _start_attempt(client: TestClient, quiz_id: int, user_token: str) -> int:
    response = client.post(
        f"/quizzes/{quiz_id}/attempts",
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert response.status_code == 201
    return response.json()["id"]


def test_all_correct_answers_give_full_score_and_100_percent(test_client: TestClient):
    quiz_id, questions = _setup_two_question_quiz(test_client)
    user_token = _login_and_get_token(test_client, "user@example.com", "UserPass123!")
    headers = {"Authorization": f"Bearer {user_token}"}
    attempt_id = _start_attempt(test_client, quiz_id, user_token)

    submit = test_client.post(
        f"/attempts/{attempt_id}/answers",
        json={
            "answers": [
                {
                    "question_id": questions[0]["id"],
                    "selected_option_id": questions[0]["correct_option_id"],
                },
                {
                    "question_id": questions[1]["id"],
                    "selected_option_id": questions[1]["correct_option_id"],
                },
            ]
        },
        headers=headers,
    )
    assert submit.status_code == 200
    body = submit.json()
    assert body["score"] == 5
    assert body["percentage"] == 100.0
    assert body["status"] == "completed"

    result = test_client.get(f"/attempts/{attempt_id}/result", headers=headers).json()
    assert result["score"] == 5
    assert result["maximum_possible_score"] == 5
    assert result["percentage"] == 100.0
    assert result["correct_answers"] == 2
    assert result["incorrect_answers"] == 0
    assert result["unanswered_questions"] == 0


def test_all_incorrect_answers_give_zero_score(test_client: TestClient):
    quiz_id, questions = _setup_two_question_quiz(test_client)
    user_token = _login_and_get_token(test_client, "user@example.com", "UserPass123!")
    headers = {"Authorization": f"Bearer {user_token}"}
    attempt_id = _start_attempt(test_client, quiz_id, user_token)

    wrong_q1 = next(
        opt["id"]
        for opt in questions[0]["options"]
        if opt["id"] != questions[0]["correct_option_id"]
    )
    wrong_q2 = next(
        opt["id"]
        for opt in questions[1]["options"]
        if opt["id"] != questions[1]["correct_option_id"]
    )

    submit = test_client.post(
        f"/attempts/{attempt_id}/answers",
        json={
            "answers": [
                {"question_id": questions[0]["id"], "selected_option_id": wrong_q1},
                {"question_id": questions[1]["id"], "selected_option_id": wrong_q2},
            ]
        },
        headers=headers,
    )
    assert submit.status_code == 200
    body = submit.json()
    assert body["score"] == 0
    assert body["percentage"] == 0.0

    result = test_client.get(f"/attempts/{attempt_id}/result", headers=headers).json()
    assert result["score"] == 0
    assert result["percentage"] == 0.0
    assert result["correct_answers"] == 0
    assert result["incorrect_answers"] == 2


def test_mixed_answers_calculate_partial_score_and_percentage(test_client: TestClient):
    quiz_id, questions = _setup_two_question_quiz(test_client)
    user_token = _login_and_get_token(test_client, "user@example.com", "UserPass123!")
    headers = {"Authorization": f"Bearer {user_token}"}
    attempt_id = _start_attempt(test_client, quiz_id, user_token)

    wrong_q2 = next(
        opt["id"]
        for opt in questions[1]["options"]
        if opt["id"] != questions[1]["correct_option_id"]
    )

    submit = test_client.post(
        f"/attempts/{attempt_id}/answers",
        json={
            "answers": [
                {
                    "question_id": questions[0]["id"],
                    "selected_option_id": questions[0]["correct_option_id"],
                },
                {"question_id": questions[1]["id"], "selected_option_id": wrong_q2},
            ]
        },
        headers=headers,
    )
    assert submit.status_code == 200
    body = submit.json()
    assert body["score"] == 2
    assert body["percentage"] == 40.0

    result = test_client.get(f"/attempts/{attempt_id}/result", headers=headers).json()
    assert result["score"] == 2
    assert result["maximum_possible_score"] == 5
    assert result["percentage"] == 40.0
    assert result["correct_answers"] == 1
    assert result["incorrect_answers"] == 1


def test_unanswered_questions_are_counted_and_receive_no_points(test_client: TestClient):
    quiz_id, questions = _setup_two_question_quiz(test_client)
    user_token = _login_and_get_token(test_client, "user@example.com", "UserPass123!")
    headers = {"Authorization": f"Bearer {user_token}"}
    attempt_id = _start_attempt(test_client, quiz_id, user_token)

    submit = test_client.post(
        f"/attempts/{attempt_id}/answers",
        json={
            "answers": [
                {
                    "question_id": questions[0]["id"],
                    "selected_option_id": questions[0]["correct_option_id"],
                }
            ]
        },
        headers=headers,
    )
    assert submit.status_code == 200
    assert submit.json()["score"] == 2
    assert submit.json()["percentage"] == 40.0
    assert submit.json()["answers_submitted"] == 1

    result = test_client.get(f"/attempts/{attempt_id}/result", headers=headers).json()
    assert result["total_questions"] == 2
    assert result["answered_questions"] == 1
    assert result["unanswered_questions"] == 1
    assert result["correct_answers"] == 1
    assert result["incorrect_answers"] == 0
    assert result["question_reviews"][1]["selected_answer_text"] is None
    assert result["question_reviews"][1]["is_correct"] is False


def test_duplicate_question_in_submission_is_rejected_without_scoring(
    test_client: TestClient,
):
    quiz_id, questions = _setup_two_question_quiz(test_client)
    user_token = _login_and_get_token(test_client, "user@example.com", "UserPass123!")
    headers = {"Authorization": f"Bearer {user_token}"}
    attempt_id = _start_attempt(test_client, quiz_id, user_token)

    duplicate_submit = test_client.post(
        f"/attempts/{attempt_id}/answers",
        json={
            "answers": [
                {
                    "question_id": questions[0]["id"],
                    "selected_option_id": questions[0]["correct_option_id"],
                },
                {
                    "question_id": questions[0]["id"],
                    "selected_option_id": questions[0]["correct_option_id"],
                },
            ]
        },
        headers=headers,
    )
    assert duplicate_submit.status_code == 409

    result = test_client.get(f"/attempts/{attempt_id}/result", headers=headers).json()
    assert result["status"] == "in_progress"
    assert result["answered_questions"] == 0
    assert result["score"] is None


def test_resubmitting_after_attempt_completed_is_rejected(test_client: TestClient):
    quiz_id, questions = _setup_two_question_quiz(test_client)
    user_token = _login_and_get_token(test_client, "user@example.com", "UserPass123!")
    headers = {"Authorization": f"Bearer {user_token}"}
    attempt_id = _start_attempt(test_client, quiz_id, user_token)

    first_submit = test_client.post(
        f"/attempts/{attempt_id}/answers",
        json={
            "answers": [
                {
                    "question_id": questions[0]["id"],
                    "selected_option_id": questions[0]["correct_option_id"],
                }
            ]
        },
        headers=headers,
    )
    assert first_submit.status_code == 200

    second_submit = test_client.post(
        f"/attempts/{attempt_id}/answers",
        json={
            "answers": [
                {
                    "question_id": questions[1]["id"],
                    "selected_option_id": questions[1]["correct_option_id"],
                }
            ]
        },
        headers=headers,
    )
    assert second_submit.status_code == 409

    result = test_client.get(f"/attempts/{attempt_id}/result", headers=headers).json()
    assert result["score"] == 2
    assert result["answered_questions"] == 1
