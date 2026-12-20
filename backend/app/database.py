from pathlib import Path

from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import declarative_base, sessionmaker


DATABASE_PATH = Path(__file__).resolve().parent.parent / "quizmaster.db"
DATABASE_URL = f"sqlite:///{DATABASE_PATH.as_posix()}"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
)


@event.listens_for(engine, "connect")
def enable_sqlite_foreign_keys(dbapi_connection, connection_record):
    """Enable SQLite foreign-key checks for every database connection."""
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)

Base = declarative_base()


def ensure_question_explanation_column(target_engine=engine):
    """Add questions.explanation on existing SQLite databases if missing."""
    with target_engine.begin() as connection:
        table_exists = connection.execute(
            text(
                "SELECT 1 FROM sqlite_master "
                "WHERE type='table' AND name='questions'"
            )
        ).first()
        if table_exists is None:
            return

        columns = {
            row[1]
            for row in connection.execute(text("PRAGMA table_info(questions)")).all()
        }
        if "explanation" not in columns:
            connection.execute(
                text("ALTER TABLE questions ADD COLUMN explanation TEXT")
            )


def initialize_database(target_engine=engine):
    """Create missing tables and apply safe column updates."""
    import app.models  # noqa: F401

    Base.metadata.create_all(bind=target_engine)
    ensure_question_explanation_column(target_engine)


def get_db():
    """Provide a database session and close it after the request finishes."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
