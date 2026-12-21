"""Database engine and session setup."""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from .paths import app_dir

DB_PATH = app_dir() / "project.db"
ENGINE = create_engine(f"sqlite:///{DB_PATH.as_posix()}", echo=False, future=True)
SessionLocal = sessionmaker(bind=ENGINE, autoflush=False, autocommit=False)


def get_session():
    """Yield a new SQLAlchemy session."""
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
