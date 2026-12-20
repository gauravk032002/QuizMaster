from fastapi.testclient import TestClient

from app.database import get_db
from app.models import User
from main import app


def _login_as_admin(client: TestClient) -> str:
    response = client.post(
        "/auth/login",
        json={"email": "admin@example.com", "password": "AdminPass123!"},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def test_register_with_missing_required_fields_returns_422(test_client: TestClient):
    response = test_client.post(
        "/auth/register",
        json={"email": "newuser@example.com"},
    )
    assert response.status_code == 422


def test_register_with_existing_email_returns_409(test_client: TestClient):
    response = test_client.post(
        "/auth/register",
        json={
            "name": "Duplicate User",
            "email": "user@example.com",
            "password": "Password123!",
        },
    )
    assert response.status_code == 409


def test_login_with_incorrect_password_returns_401(test_client: TestClient):
    response = test_client.post(
        "/auth/login",
        json={
            "email": "user@example.com",
            "password": "WrongPassword123!",
        },
    )
    assert response.status_code == 401


def test_create_category_with_missing_or_empty_name_returns_422(test_client: TestClient):
    admin_token = _login_as_admin(test_client)
    headers = {"Authorization": f"Bearer {admin_token}"}

    missing_name = test_client.post("/categories", json={}, headers=headers)
    assert missing_name.status_code == 422

    empty_name = test_client.post(
        "/categories",
        json={"name": "   "},
        headers=headers,
    )
    assert empty_name.status_code == 422


def test_create_quiz_with_missing_or_invalid_fields_returns_422(test_client: TestClient):
    admin_token = _login_as_admin(test_client)
    headers = {"Authorization": f"Bearer {admin_token}"}

    category_response = test_client.post(
        "/categories",
        json={"name": "Science"},
        headers=headers,
    )
    assert category_response.status_code == 201
    category_id = category_response.json()["id"]

    missing_fields = test_client.post("/quizzes", json={}, headers=headers)
    assert missing_fields.status_code == 422

    invalid_difficulty = test_client.post(
        "/quizzes",
        json={
            "category_id": category_id,
            "title": "Physics 101",
            "difficulty": "expert",
        },
        headers=headers,
    )
    assert invalid_difficulty.status_code == 422

    invalid_time_limit = test_client.post(
        "/quizzes",
        json={
            "category_id": category_id,
            "title": "Physics 101",
            "difficulty": "easy",
            "time_limit_seconds": 0,
        },
        headers=headers,
    )
    assert invalid_time_limit.status_code == 422


def test_two_users_can_register_with_same_password_stored_as_argon2_hashes(
    test_client: TestClient,
):
    reg_a = test_client.post(
        "/auth/register",
        json={
            "name": "User A",
            "email": "user1@example.com",
            "password": "SharedPass123",
        },
    )
    assert reg_a.status_code == 201

    reg_b = test_client.post(
        "/auth/register",
        json={
            "name": "User B",
            "email": "user2@example.com",
            "password": "SharedPass123",
        },
    )
    assert reg_b.status_code == 201

    data_a = reg_a.json()
    data_b = reg_b.json()
    assert data_a["id"] != data_b["id"]

    db_gen = app.dependency_overrides[get_db]()
    db = next(db_gen)
    try:
        user_a = db.get(User, data_a["id"])
        user_b = db.get(User, data_b["id"])
        assert user_a is not None and user_b is not None
        assert user_a.password_hash != "SharedPass123"
        assert user_b.password_hash != "SharedPass123"
        assert user_a.password_hash.startswith("$argon2")
        assert user_b.password_hash.startswith("$argon2")
        assert user_a.password_hash != user_b.password_hash
    finally:
        db_gen.close()
