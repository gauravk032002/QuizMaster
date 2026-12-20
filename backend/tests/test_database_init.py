from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import sessionmaker

from app.database import initialize_database
from app.models import Category


EXPECTED_TABLES = {
    "users",
    "categories",
    "quizzes",
    "questions",
    "options",
    "quiz_attempts",
    "user_answers",
}


def test_initialize_database_creates_all_tables_and_explanation_column(tmp_path):
    db_path = tmp_path / "fresh.db"
    temp_engine = create_engine(
        f"sqlite:///{db_path.as_posix()}",
        connect_args={"check_same_thread": False},
    )
    try:
        initialize_database(temp_engine)
        inspector = inspect(temp_engine)
        tables = set(inspector.get_table_names())
        assert EXPECTED_TABLES.issubset(tables)

        question_columns = {
            column["name"] for column in inspector.get_columns("questions")
        }
        assert "explanation" in question_columns
    finally:
        temp_engine.dispose()


def test_initialize_database_is_idempotent_and_preserves_existing_records(tmp_path):
    db_path = tmp_path / "existing.db"
    temp_engine = create_engine(
        f"sqlite:///{db_path.as_posix()}",
        connect_args={"check_same_thread": False},
    )
    Session = sessionmaker(autocommit=False, autoflush=False, bind=temp_engine)
    try:
        initialize_database(temp_engine)

        db = Session()
        db.add(Category(name="Physics", description="Mechanics and optics"))
        db.commit()
        db.close()

        # Calling initialize_database a second time must succeed and keep data.
        initialize_database(temp_engine)

        with temp_engine.connect() as connection:
            names = [
                row[0]
                for row in connection.execute(
                    text("SELECT name FROM categories")
                ).all()
            ]
        assert names == ["Physics"]
    finally:
        temp_engine.dispose()
