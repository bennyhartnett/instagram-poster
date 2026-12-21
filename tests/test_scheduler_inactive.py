from datetime import datetime, timedelta

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend import scheduler
from backend.models import Base, Video


def create_session():
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine)()


def test_deleted_videos_are_not_posted(monkeypatch):
    session = create_session()
    due = datetime.utcnow() - timedelta(hours=1)
    active = Video(file_path="a.mp4", sha256="a", scheduled_at=due)
    deleted = Video(file_path="d.mp4", sha256="d", scheduled_at=due, is_active=False)
    session.add_all([active, deleted])
    session.commit()

    posted = []
    monkeypatch.setattr(scheduler, "post_to_instagram", lambda s, v: posted.append(v))
    scheduler.post_due_videos(session, max_posts_per_day=10)

    assert posted == [active]
