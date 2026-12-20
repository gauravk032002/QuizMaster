from fastapi.testclient import TestClient


def _login_and_get_token(client: TestClient, email: str, password: str) -> str:
    response = client.post(
        "/auth/login",
        json={"email": email, "password": password},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def test_create_category_without_token_returns_401(test_client: TestClient):
    response = test_client.post(
        "/categories",
        json={"name": "History", "description": "World history quizzes"},
    )
    assert response.status_code == 401


def test_create_category_as_normal_user_returns_403(test_client: TestClient):
    token = _login_and_get_token(test_client, "user@example.com", "UserPass123!")
    response = test_client.post(
        "/categories",
        json={"name": "History", "description": "World history quizzes"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 403


def test_create_category_as_admin_succeeds(test_client: TestClient):
    token = _login_and_get_token(test_client, "admin@example.com", "AdminPass123!")
    response = test_client.post(
        "/categories",
        json={"name": "History", "description": "World history quizzes"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "History"
    assert data["description"] == "World history quizzes"
