from datetime import datetime, timedelta

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend import scheduler
from backend.models import Base, Video


def create_session():
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine)()


def test_failed_videos_are_not_retried(monkeypatch):
    session = create_session()
    due = datetime.utcnow() - timedelta(hours=1)
    ok = Video(file_path="ok.mp4", sha256="ok", scheduled_at=due)
    failed = Video(file_path="bad.mp4", sha256="bad", scheduled_at=due, last_error="Session has expired")
    session.add_all([ok, failed])
    session.commit()

    posted = []
    monkeypatch.setattr(scheduler, "post_to_instagram", lambda s, v: posted.append(v))
    scheduler.post_due_videos(session, max_posts_per_day=10)

    assert posted == [ok]
