import pytest
from fastapi.testclient import TestClient

from app.config import parse_cors_origins
from main import create_app


def test_default_cors_origin_allows_localhost_5173(test_client: TestClient):
    response = test_client.get(
        "/categories",
        headers={"Origin": "http://localhost:5173"},
    )
    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "http://localhost:5173"


def test_additional_configured_cors_origin_is_allowed():
    origins = parse_cors_origins("http://localhost:5173, https://quiz.example.com/")
    assert origins == ["http://localhost:5173", "https://quiz.example.com"]

    custom_app = create_app(cors_origins=origins)
    with TestClient(custom_app) as client:
        response = client.options(
            "/categories",
            headers={
                "Origin": "https://quiz.example.com",
                "Access-Control-Request-Method": "GET",
            },
        )
        assert response.status_code == 200
        assert (
            response.headers.get("access-control-allow-origin")
            == "https://quiz.example.com"
        )


def test_unconfigured_cors_origin_is_rejected(test_client: TestClient):
    response = test_client.options(
        "/categories",
        headers={
            "Origin": "https://untrusted.example.com",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert response.status_code == 400
    assert "access-control-allow-origin" not in response.headers


def test_wildcard_cors_origin_is_rejected():
    with pytest.raises(RuntimeError):
        parse_cors_origins("*")
