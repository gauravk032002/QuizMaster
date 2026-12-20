from fastapi.testclient import TestClient


def _login_and_get_token(client: TestClient, email: str, password: str) -> str:
    response = client.post(
        "/auth/login",
        json={"email": email, "password": password},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def _register_user(client: TestClient, name: str, email: str, password: str) -> None:
    response = client.post(
        "/auth/register",
        json={"name": name, "email": email, "password": password},
    )
    assert response.status_code == 201


def _create_published_quiz(client: TestClient) -> tuple[int, int, int]:
    admin_token = _login_and_get_token(client, "admin@example.com", "AdminPass123!")
    headers = {"Authorization": f"Bearer {admin_token}"}

    category = client.post(
        "/categories",
        json={"name": "Chemistry"},
        headers=headers,
    )
    assert category.status_code == 201

    quiz = client.post(
        "/quizzes",
        json={
            "category_id": category.json()["id"],
            "title": "Basics of Matter",
            "difficulty": "easy",
        },
        headers=headers,
    )
    assert quiz.status_code == 201
    quiz_id = quiz.json()["id"]

    question = client.post(
        f"/quizzes/{quiz_id}/questions",
        json={
            "question_text": "What is the chemical formula for water?",
            "points": 1,
            "question_order": 1,
            "explanation": "Water is composed of two hydrogen atoms and one oxygen atom.",
            "options": [
                {"option_text": "H2O", "option_order": 1},
                {"option_text": "CO2", "option_order": 2},
            ],
            "correct_option_order": 1,
        },
        headers=headers,
    )
    assert question.status_code == 201
    question_data = question.json()

    publish = client.post(f"/quizzes/{quiz_id}/publish", headers=headers)
    assert publish.status_code == 200

    return quiz_id, question_data["id"], question_data["options"][0]["id"]


def test_public_quiz_questions_hide_correct_answers_and_explanations(
    test_client: TestClient,
):
    quiz_id, _, _ = _create_published_quiz(test_client)
    user_token = _login_and_get_token(test_client, "user@example.com", "UserPass123!")
    headers = {"Authorization": f"Bearer {user_token}"}

    detail_response = test_client.get(f"/quizzes/{quiz_id}", headers=headers)
    assert detail_response.status_code == 200

    questions_response = test_client.get(
        f"/quizzes/{quiz_id}/questions",
        headers=headers,
    )
    assert questions_response.status_code == 200
    questions = questions_response.json()
    assert len(questions) == 1

    question = questions[0]
    for hidden_field in (
        "correct_option_id",
        "correct_option",
        "correct_answer",
        "correct_answer_text",
        "explanation",
    ):
        assert hidden_field not in question

    for option in question["options"]:
        assert "is_correct" not in option


def test_attempt_result_ownership_rejects_other_user(test_client: TestClient):
    quiz_id, _, _ = _create_published_quiz(test_client)
    _register_user(test_client, "User B", "userb@example.com", "UserBPass123!")

    user_a_token = _login_and_get_token(test_client, "user@example.com", "UserPass123!")
    user_b_token = _login_and_get_token(test_client, "userb@example.com", "UserBPass123!")

    attempt = test_client.post(
        f"/quizzes/{quiz_id}/attempts",
        headers={"Authorization": f"Bearer {user_a_token}"},
    )
    assert attempt.status_code == 201
    attempt_id = attempt.json()["id"]

    result_response = test_client.get(
        f"/attempts/{attempt_id}/result",
        headers={"Authorization": f"Bearer {user_b_token}"},
    )
    assert result_response.status_code == 403


def test_answer_submission_ownership_rejects_other_user(test_client: TestClient):
    quiz_id, question_id, option_id = _create_published_quiz(test_client)
    _register_user(test_client, "User B", "userb@example.com", "UserBPass123!")

    user_a_token = _login_and_get_token(test_client, "user@example.com", "UserPass123!")
    user_b_token = _login_and_get_token(test_client, "userb@example.com", "UserBPass123!")

    attempt = test_client.post(
        f"/quizzes/{quiz_id}/attempts",
        headers={"Authorization": f"Bearer {user_a_token}"},
    )
    assert attempt.status_code == 201
    attempt_id = attempt.json()["id"]

    submit_response = test_client.post(
        f"/attempts/{attempt_id}/answers",
        json={
            "answers": [
                {"question_id": question_id, "selected_option_id": option_id}
            ]
        },
        headers={"Authorization": f"Bearer {user_b_token}"},
    )
    assert submit_response.status_code == 403
