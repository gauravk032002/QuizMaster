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


def _create_published_quiz_with_explanation(client: TestClient) -> tuple[int, dict]:
    admin_token = _login_and_get_token(client, "admin@example.com", "AdminPass123!")
    headers = {"Authorization": f"Bearer {admin_token}"}

    category = client.post(
        "/categories",
        json={"name": "Science"},
        headers=headers,
    )
    assert category.status_code == 201

    quiz = client.post(
        "/quizzes",
        json={
            "category_id": category.json()["id"],
            "title": "Water Quiz",
            "difficulty": "easy",
        },
        headers=headers,
    )
    assert quiz.status_code == 201
    quiz_id = quiz.json()["id"]

    question = client.post(
        f"/quizzes/{quiz_id}/questions",
        json={
            "question_text": "What is the formula for water?",
            "points": 2,
            "question_order": 1,
            "explanation": "Water is H2O, two hydrogen atoms and one oxygen atom.",
            "options": [
                {"option_text": "H2O", "option_order": 1},
                {"option_text": "CO2", "option_order": 2},
            ],
            "correct_option_order": 1,
        },
        headers=headers,
    )
    assert question.status_code == 201

    publish = client.post(f"/quizzes/{quiz_id}/publish", headers=headers)
    assert publish.status_code == 200

    return quiz_id, question.json()


def test_user_retrieves_own_attempt_history(test_client: TestClient):
    quiz_id, question = _create_published_quiz_with_explanation(test_client)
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

    history_response = test_client.get("/users/me/attempts", headers=headers)
    assert history_response.status_code == 200
    history = history_response.json()
    assert len(history) == 1
    assert history[0]["attempt_id"] == attempt_id
    assert history[0]["quiz_id"] == quiz_id
    assert history[0]["quiz_title"] == "Water Quiz"
    assert history[0]["score"] == 2
    assert history[0]["maximum_possible_score"] == 2
    assert history[0]["percentage"] == 100.0
    assert history[0]["status"] == "completed"


def test_user_cannot_retrieve_another_users_attempt_history(test_client: TestClient):
    quiz_id, _ = _create_published_quiz_with_explanation(test_client)
    _register_user(test_client, "User B", "userb@example.com", "UserBPass123!")

    user_a_token = _login_and_get_token(test_client, "user@example.com", "UserPass123!")
    user_b_token = _login_and_get_token(test_client, "userb@example.com", "UserBPass123!")

    attempt = test_client.post(
        f"/quizzes/{quiz_id}/attempts",
        headers={"Authorization": f"Bearer {user_a_token}"},
    )
    assert attempt.status_code == 201

    user_b_history = test_client.get(
        "/users/me/attempts",
        headers={"Authorization": f"Bearer {user_b_token}"},
    )
    assert user_b_history.status_code == 200
    assert user_b_history.json() == []


def test_completed_attempt_result_includes_answers_correctness_and_explanation(
    test_client: TestClient,
):
    quiz_id, question = _create_published_quiz_with_explanation(test_client)
    user_token = _login_and_get_token(test_client, "user@example.com", "UserPass123!")
    headers = {"Authorization": f"Bearer {user_token}"}

    attempt = test_client.post(f"/quizzes/{quiz_id}/attempts", headers=headers)
    assert attempt.status_code == 201
    attempt_id = attempt.json()["id"]

    wrong_option = next(
        opt
        for opt in question["options"]
        if opt["id"] != question["correct_option_id"]
    )
    submit = test_client.post(
        f"/attempts/{attempt_id}/answers",
        json={
            "answers": [
                {
                    "question_id": question["id"],
                    "selected_option_id": wrong_option["id"],
                }
            ]
        },
        headers=headers,
    )
    assert submit.status_code == 200

    result_response = test_client.get(
        f"/attempts/{attempt_id}/result",
        headers=headers,
    )
    assert result_response.status_code == 200
    result = result_response.json()
    assert result["status"] == "completed"
    assert len(result["question_reviews"]) == 1

    review = result["question_reviews"][0]
    assert review["question_id"] == question["id"]
    assert review["selected_answer_text"] == "CO2"
    assert review["correct_answer_text"] == "H2O"
    assert review["is_correct"] is False
    assert (
        review["explanation"]
        == "Water is H2O, two hydrogen atoms and one oxygen atom."
    )


def test_in_progress_attempt_hides_correct_answers_and_explanations(
    test_client: TestClient,
):
    quiz_id, _ = _create_published_quiz_with_explanation(test_client)
    user_token = _login_and_get_token(test_client, "user@example.com", "UserPass123!")
    headers = {"Authorization": f"Bearer {user_token}"}

    attempt = test_client.post(f"/quizzes/{quiz_id}/attempts", headers=headers)
    assert attempt.status_code == 201
    attempt_id = attempt.json()["id"]

    result_response = test_client.get(
        f"/attempts/{attempt_id}/result",
        headers=headers,
    )
    assert result_response.status_code == 200
    result = result_response.json()
    assert result["status"] == "in_progress"
    assert result["question_reviews"] is None
    assert result["correct_answers"] is None
    assert result["incorrect_answers"] is None
    assert result["score"] is None


def test_attempt_history_pagination_returns_expected_pages(test_client: TestClient):
    quiz_id, _ = _create_published_quiz_with_explanation(test_client)
    user_token = _login_and_get_token(test_client, "user@example.com", "UserPass123!")
    headers = {"Authorization": f"Bearer {user_token}"}

    created_ids = []
    for _ in range(3):
        attempt = test_client.post(f"/quizzes/{quiz_id}/attempts", headers=headers)
        assert attempt.status_code == 201
        created_ids.append(attempt.json()["id"])

    page_1 = test_client.get(
        "/users/me/attempts?limit=2&offset=0",
        headers=headers,
    )
    assert page_1.status_code == 200
    page_1_ids = [item["attempt_id"] for item in page_1.json()]
    assert len(page_1_ids) == 2

    page_2 = test_client.get(
        "/users/me/attempts?limit=2&offset=2",
        headers=headers,
    )
    assert page_2.status_code == 200
    page_2_ids = [item["attempt_id"] for item in page_2.json()]
    assert len(page_2_ids) == 1

    # Combined pages cover all 3 attempts without duplicates, newest first.
    combined_ids = page_1_ids + page_2_ids
    assert set(combined_ids) == set(created_ids)
    assert combined_ids == list(reversed(created_ids))
