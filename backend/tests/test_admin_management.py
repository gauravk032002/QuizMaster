from fastapi.testclient import TestClient


def _login_and_get_token(client: TestClient, email: str, password: str) -> str:
    response = client.post(
        "/auth/login",
        json={"email": email, "password": password},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def _admin_headers(client: TestClient) -> dict[str, str]:
    token = _login_and_get_token(client, "admin@example.com", "AdminPass123!")
    return {"Authorization": f"Bearer {token}"}


def _user_headers(client: TestClient) -> dict[str, str]:
    token = _login_and_get_token(client, "user@example.com", "UserPass123!")
    return {"Authorization": f"Bearer {token}"}


def test_admin_can_create_and_list_categories(test_client: TestClient):
    headers = _admin_headers(test_client)

    created = test_client.post(
        "/categories",
        json={"name": "Geography", "description": "World capitals and maps"},
        headers=headers,
    )
    assert created.status_code == 201
    category = created.json()
    assert category["name"] == "Geography"

    listed = test_client.get("/categories")
    assert listed.status_code == 200
    assert any(item["id"] == category["id"] for item in listed.json())


def test_admin_can_create_update_and_delete_quiz(test_client: TestClient):
    headers = _admin_headers(test_client)
    category = test_client.post(
        "/categories",
        json={"name": "Literature"},
        headers=headers,
    ).json()

    created = test_client.post(
        "/quizzes",
        json={
            "category_id": category["id"],
            "title": "Classic Novels",
            "description": "Draft quiz",
            "difficulty": "easy",
            "time_limit_seconds": 300,
        },
        headers=headers,
    )
    assert created.status_code == 201
    quiz_id = created.json()["id"]
    assert created.json()["publication_status"] == "draft"

    updated = test_client.put(
        f"/quizzes/{quiz_id}",
        json={
            "category_id": category["id"],
            "title": "Modern & Classic Novels",
            "description": "Updated description",
            "difficulty": "medium",
            "time_limit_seconds": 600,
        },
        headers=headers,
    )
    assert updated.status_code == 200
    assert updated.json()["title"] == "Modern & Classic Novels"
    assert updated.json()["difficulty"] == "medium"

    deleted = test_client.delete(f"/quizzes/{quiz_id}", headers=headers)
    assert deleted.status_code == 204

    admin_list = test_client.get("/quizzes/admin", headers=headers)
    assert admin_list.status_code == 200
    assert all(item["id"] != quiz_id for item in admin_list.json())


def test_admin_can_add_update_and_delete_questions_and_options(test_client: TestClient):
    headers = _admin_headers(test_client)
    category_id = test_client.post(
        "/categories",
        json={"name": "Computing"},
        headers=headers,
    ).json()["id"]
    quiz_id = test_client.post(
        "/quizzes",
        json={"category_id": category_id, "title": "Python", "difficulty": "easy"},
        headers=headers,
    ).json()["id"]

    created = test_client.post(
        f"/quizzes/{quiz_id}/questions",
        json={
            "question_text": "What is len('abc')?",
            "points": 1,
            "question_order": 1,
            "explanation": "len returns character count.",
            "options": [
                {"option_text": "2", "option_order": 1},
                {"option_text": "3", "option_order": 2},
            ],
            "correct_option_order": 2,
        },
        headers=headers,
    )
    assert created.status_code == 201
    question_id = created.json()["id"]

    updated = test_client.put(
        f"/questions/{question_id}",
        json={
            "question_text": "What does len('abcd') return?",
            "points": 2,
            "question_order": 1,
            "explanation": "Four characters.",
            "options": [
                {"option_text": "3", "option_order": 1},
                {"option_text": "4", "option_order": 2},
                {"option_text": "5", "option_order": 3},
            ],
            "correct_option_order": 2,
        },
        headers=headers,
    )
    assert updated.status_code == 200
    assert updated.json()["points"] == 2
    assert len(updated.json()["options"]) == 3

    deleted = test_client.delete(f"/questions/{question_id}", headers=headers)
    assert deleted.status_code == 204

    admin_questions = test_client.get(
        f"/admin/quizzes/{quiz_id}/questions",
        headers=headers,
    )
    assert admin_questions.status_code == 200
    assert admin_questions.json() == []


def test_admin_can_publish_and_unpublish_valid_quiz(test_client: TestClient):
    headers = _admin_headers(test_client)
    category_id = test_client.post(
        "/categories",
        json={"name": "Biology"},
        headers=headers,
    ).json()["id"]
    quiz_id = test_client.post(
        "/quizzes",
        json={"category_id": category_id, "title": "Cells", "difficulty": "easy"},
        headers=headers,
    ).json()["id"]

    test_client.post(
        f"/quizzes/{quiz_id}/questions",
        json={
            "question_text": "Powerhouse of the cell?",
            "points": 1,
            "question_order": 1,
            "options": [
                {"option_text": "Mitochondria", "option_order": 1},
                {"option_text": "Ribosome", "option_order": 2},
            ],
            "correct_option_order": 1,
        },
        headers=headers,
    )

    published = test_client.post(f"/quizzes/{quiz_id}/publish", headers=headers)
    assert published.status_code == 200
    assert published.json()["publication_status"] == "published"

    unpublished = test_client.post(f"/quizzes/{quiz_id}/unpublish", headers=headers)
    assert unpublished.status_code == 200
    assert unpublished.json()["publication_status"] == "draft"


def test_publishing_quiz_with_no_questions_or_invalid_question_is_rejected(
    test_client: TestClient,
):
    headers = _admin_headers(test_client)
    category_id = test_client.post(
        "/categories",
        json={"name": "Validation"},
        headers=headers,
    ).json()["id"]
    quiz_id = test_client.post(
        "/quizzes",
        json={"category_id": category_id, "title": "Empty Quiz", "difficulty": "easy"},
        headers=headers,
    ).json()["id"]

    publish_empty = test_client.post(f"/quizzes/{quiz_id}/publish", headers=headers)
    assert publish_empty.status_code == 422

    # Adding a question with fewer than 2 options is rejected before publish too.
    invalid_question = test_client.post(
        f"/quizzes/{quiz_id}/questions",
        json={
            "question_text": "Only one option?",
            "points": 1,
            "question_order": 1,
            "options": [{"option_text": "Only", "option_order": 1}],
            "correct_option_order": 1,
        },
        headers=headers,
    )
    assert invalid_question.status_code == 422


def test_editing_protected_question_content_while_published_is_rejected(
    test_client: TestClient,
):
    headers = _admin_headers(test_client)
    category_id = test_client.post(
        "/categories",
        json={"name": "Locked"},
        headers=headers,
    ).json()["id"]
    quiz_id = test_client.post(
        "/quizzes",
        json={"category_id": category_id, "title": "Locked Quiz", "difficulty": "easy"},
        headers=headers,
    ).json()["id"]

    q = test_client.post(
        f"/quizzes/{quiz_id}/questions",
        json={
            "question_text": "2 + 2 = ?",
            "points": 1,
            "question_order": 1,
            "options": [
                {"option_text": "4", "option_order": 1},
                {"option_text": "5", "option_order": 2},
            ],
            "correct_option_order": 1,
        },
        headers=headers,
    ).json()

    assert test_client.post(f"/quizzes/{quiz_id}/publish", headers=headers).status_code == 200

    add_while_published = test_client.post(
        f"/quizzes/{quiz_id}/questions",
        json={
            "question_text": "3 + 3 = ?",
            "points": 1,
            "question_order": 2,
            "options": [
                {"option_text": "6", "option_order": 1},
                {"option_text": "7", "option_order": 2},
            ],
            "correct_option_order": 1,
        },
        headers=headers,
    )
    assert add_while_published.status_code == 409

    edit_while_published = test_client.put(
        f"/questions/{q['id']}",
        json={
            "question_text": "2 + 2 = ?",
            "points": 1,
            "question_order": 1,
            "explanation": "Cannot edit while published.",
            "options": [
                {"option_text": "4", "option_order": 1},
                {"option_text": "5", "option_order": 2},
            ],
            "correct_option_order": 1,
        },
        headers=headers,
    )
    assert edit_while_published.status_code == 409

    delete_while_published = test_client.delete(
        f"/questions/{q['id']}",
        headers=headers,
    )
    assert delete_while_published.status_code == 409


def test_explanation_only_update_requires_unpublish_and_works_with_attempts(
    test_client: TestClient,
):
    admin_headers = _admin_headers(test_client)
    user_headers = _user_headers(test_client)

    category_id = test_client.post(
        "/categories",
        json={"name": "Math"},
        headers=admin_headers,
    ).json()["id"]
    quiz_id = test_client.post(
        "/quizzes",
        json={"category_id": category_id, "title": "Arithmetic", "difficulty": "easy"},
        headers=admin_headers,
    ).json()["id"]
    q = test_client.post(
        f"/quizzes/{quiz_id}/questions",
        json={
            "question_text": "5 * 2 = ?",
            "points": 2,
            "question_order": 1,
            "options": [
                {"option_text": "10", "option_order": 1},
                {"option_text": "12", "option_order": 2},
            ],
            "correct_option_order": 1,
        },
        headers=admin_headers,
    ).json()

    assert test_client.post(f"/quizzes/{quiz_id}/publish", headers=admin_headers).status_code == 200

    # User creates an attempt and submits an answer.
    attempt_id = test_client.post(
        f"/quizzes/{quiz_id}/attempts",
        headers=user_headers,
    ).json()["id"]
    test_client.post(
        f"/attempts/{attempt_id}/answers",
        json={
            "answers": [
                {
                    "question_id": q["id"],
                    "selected_option_id": q["correct_option_id"],
                }
            ]
        },
        headers=user_headers,
    )

    # Explanation-only update is rejected while published.
    blocked_while_published = test_client.put(
        f"/questions/{q['id']}",
        json={
            "question_text": "5 * 2 = ?",
            "points": 2,
            "question_order": 1,
            "explanation": "5 times 2 equals 10.",
            "options": [
                {"option_text": "10", "option_order": 1},
                {"option_text": "12", "option_order": 2},
            ],
            "correct_option_order": 1,
        },
        headers=admin_headers,
    )
    assert blocked_while_published.status_code == 409

    # After unpublishing, explanation-only update succeeds even with attempts.
    assert test_client.post(f"/quizzes/{quiz_id}/unpublish", headers=admin_headers).status_code == 200
    allowed_after_unpublish = test_client.put(
        f"/questions/{q['id']}",
        json={
            "question_text": "5 * 2 = ?",
            "points": 2,
            "question_order": 1,
            "explanation": "5 times 2 equals 10.",
            "options": [
                {"option_text": "10", "option_order": 1},
                {"option_text": "12", "option_order": 2},
            ],
            "correct_option_order": 1,
        },
        headers=admin_headers,
    )
    assert allowed_after_unpublish.status_code == 200
    assert allowed_after_unpublish.json()["explanation"] == "5 times 2 equals 10."

    # Non-explanation changes remain blocked because attempts exist.
    blocked_text_change = test_client.put(
        f"/questions/{q['id']}",
        json={
            "question_text": "5 * 3 = ?",
            "points": 2,
            "question_order": 1,
            "explanation": "5 times 2 equals 10.",
            "options": [
                {"option_text": "10", "option_order": 1},
                {"option_text": "12", "option_order": 2},
            ],
            "correct_option_order": 1,
        },
        headers=admin_headers,
    )
    assert blocked_text_change.status_code == 409


def test_normal_user_cannot_perform_admin_management_operations(test_client: TestClient):
    admin_headers = _admin_headers(test_client)
    user_headers = _user_headers(test_client)

    category_id = test_client.post(
        "/categories",
        json={"name": "Admin Only"},
        headers=admin_headers,
    ).json()["id"]
    quiz_id = test_client.post(
        "/quizzes",
        json={"category_id": category_id, "title": "Protected", "difficulty": "easy"},
        headers=admin_headers,
    ).json()["id"]
    question_id = test_client.post(
        f"/quizzes/{quiz_id}/questions",
        json={
            "question_text": "Q1?",
            "points": 1,
            "question_order": 1,
            "options": [
                {"option_text": "A", "option_order": 1},
                {"option_text": "B", "option_order": 2},
            ],
            "correct_option_order": 1,
        },
        headers=admin_headers,
    ).json()["id"]

    assert test_client.post("/categories", json={"name": "X"}, headers=user_headers).status_code == 403
    assert test_client.get("/quizzes/admin", headers=user_headers).status_code == 403
    assert test_client.post("/quizzes", json={"category_id": category_id, "title": "X", "difficulty": "easy"}, headers=user_headers).status_code == 403
    assert test_client.put(f"/quizzes/{quiz_id}", json={"category_id": category_id, "title": "X", "difficulty": "easy"}, headers=user_headers).status_code == 403
    assert test_client.delete(f"/quizzes/{quiz_id}", headers=user_headers).status_code == 403
    assert test_client.post(f"/quizzes/{quiz_id}/publish", headers=user_headers).status_code == 403
    assert test_client.post(f"/quizzes/{quiz_id}/unpublish", headers=user_headers).status_code == 403
    assert test_client.get(f"/admin/quizzes/{quiz_id}/questions", headers=user_headers).status_code == 403
    assert test_client.post(
        f"/quizzes/{quiz_id}/questions",
        json={
            "question_text": "Q2?",
            "points": 1,
            "question_order": 2,
            "options": [
                {"option_text": "A", "option_order": 1},
                {"option_text": "B", "option_order": 2},
            ],
            "correct_option_order": 1,
        },
        headers=user_headers,
    ).status_code == 403
    assert test_client.put(
        f"/questions/{question_id}",
        json={
            "question_text": "Q1?",
            "points": 1,
            "question_order": 1,
            "explanation": "No access",
            "options": [
                {"option_text": "A", "option_order": 1},
                {"option_text": "B", "option_order": 2},
            ],
            "correct_option_order": 1,
        },
        headers=user_headers,
    ).status_code == 403
    assert test_client.delete(f"/questions/{question_id}", headers=user_headers).status_code == 403
    assert test_client.put(f"/categories/{category_id}", json={"name": "Nope"}, headers=user_headers).status_code == 403
    assert test_client.delete(f"/categories/{category_id}", headers=user_headers).status_code == 403


def test_admin_can_update_category(test_client: TestClient):
    headers = _admin_headers(test_client)
    created = test_client.post(
        "/categories",
        json={"name": "History", "description": "Old description"},
        headers=headers,
    )
    assert created.status_code == 201
    category_id = created.json()["id"]

    updated = test_client.put(
        f"/categories/{category_id}",
        json={"name": "World History", "description": "Ancient and modern eras"},
        headers=headers,
    )
    assert updated.status_code == 200
    assert updated.json()["id"] == category_id
    assert updated.json()["name"] == "World History"
    assert updated.json()["description"] == "Ancient and modern eras"

    # Updating description while keeping the same name succeeds.
    same_name = test_client.put(
        f"/categories/{category_id}",
        json={"name": "World History", "description": "   "},
        headers=headers,
    )
    assert same_name.status_code == 200
    assert same_name.json()["description"] is None


def test_update_category_rejects_duplicate_name_missing_category_and_blank_name(
    test_client: TestClient,
):
    headers = _admin_headers(test_client)
    first = test_client.post(
        "/categories",
        json={"name": "Physics"},
        headers=headers,
    ).json()
    second = test_client.post(
        "/categories",
        json={"name": "Chemistry"},
        headers=headers,
    ).json()

    duplicate = test_client.put(
        f"/categories/{second['id']}",
        json={"name": "Physics", "description": "Duplicate"},
        headers=headers,
    )
    assert duplicate.status_code == 409

    missing = test_client.put(
        "/categories/99999",
        json={"name": "Astronomy", "description": "Space"},
        headers=headers,
    )
    assert missing.status_code == 404

    blank = test_client.put(
        f"/categories/{first['id']}",
        json={"name": "   ", "description": "Blank"},
        headers=headers,
    )
    assert blank.status_code == 422


def test_admin_can_delete_unused_category(test_client: TestClient):
    headers = _admin_headers(test_client)
    created = test_client.post(
        "/categories",
        json={"name": "Temporary", "description": "Unused category"},
        headers=headers,
    )
    assert created.status_code == 201
    category_id = created.json()["id"]

    deleted = test_client.delete(f"/categories/{category_id}", headers=headers)
    assert deleted.status_code == 204

    fetched = test_client.get(f"/categories/{category_id}")
    assert fetched.status_code == 404

    missing = test_client.delete(f"/categories/{category_id}", headers=headers)
    assert missing.status_code == 404


def test_delete_category_with_associated_quizzes_is_rejected(test_client: TestClient):
    headers = _admin_headers(test_client)
    category_id = test_client.post(
        "/categories",
        json={"name": "Mathematics"},
        headers=headers,
    ).json()["id"]
    quiz_id = test_client.post(
        "/quizzes",
        json={"category_id": category_id, "title": "Algebra", "difficulty": "easy"},
        headers=headers,
    ).json()["id"]

    deleted = test_client.delete(f"/categories/{category_id}", headers=headers)
    assert deleted.status_code == 409
    assert "associated quizzes" in deleted.json()["detail"].lower()

    # Category and quiz remain intact.
    assert test_client.get(f"/categories/{category_id}").status_code == 200
    admin_quizzes = test_client.get("/quizzes/admin", headers=headers).json()
    assert any(q["id"] == quiz_id for q in admin_quizzes)


def test_unauthenticated_category_update_and_delete_are_rejected(test_client: TestClient):
    headers = _admin_headers(test_client)
    category_id = test_client.post(
        "/categories",
        json={"name": "Protected"},
        headers=headers,
    ).json()["id"]

    assert (
        test_client.put(
            f"/categories/{category_id}",
            json={"name": "Changed"},
        ).status_code
        == 401
    )
    assert test_client.delete(f"/categories/{category_id}").status_code == 401
