import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.auth_routes import password_hasher
from app.database import Base, get_db
from app.models import User
from main import app


@pytest.fixture()
def test_client():
    """Provide a FastAPI TestClient backed by an isolated in-memory SQLite DB."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine,
    )
    Base.metadata.create_all(bind=engine)

    # Seed one normal user and one administrator in the in-memory DB.
    db = TestingSessionLocal()
    db.add_all(
        [
            User(
                name="Normal User",
                email="user@example.com",
                password_hash=password_hasher.hash("UserPass123!"),
                role="user",
            ),
            User(
                name="Admin User",
                email="admin@example.com",
                password_hash=password_hasher.hash("AdminPass123!"),
                role="admin",
            ),
        ]
    )
    db.commit()
    db.close()

    def override_get_db():
        session = TestingSessionLocal()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.clear()
        engine.dispose()
