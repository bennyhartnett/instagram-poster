from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend import instagram
from backend.models import Base, Video


def create_session():
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine)()


def test_no_requests_without_token(monkeypatch):
    session = create_session()
    session.add(Video(file_path="a.mp4", sha256="a", insta_media_id="m1"))
    session.commit()

    calls = []
    monkeypatch.setattr(instagram.keyring, "get_password", lambda *a, **k: None)
    monkeypatch.setattr(instagram.requests, "get", lambda *a, **k: calls.append(a))

    instagram.refresh_metrics(session)

    assert calls == []
