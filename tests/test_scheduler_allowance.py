from datetime import datetime, timedelta

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend import scheduler
from backend.models import Base, Video


def create_session():
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine)()


def test_no_posts_when_over_daily_limit(monkeypatch):
    session = create_session()
    now = datetime.utcnow()
    session.add_all([
        # One post stamped in local time and one in UTC, so at least one
        # counts as "today" whichever day boundary the scheduler uses.
        Video(file_path="p1.mp4", sha256="p1", posted_at=datetime.now()),
        Video(file_path="p2.mp4", sha256="p2", posted_at=now),
        Video(file_path="q1.mp4", sha256="q1", scheduled_at=now - timedelta(hours=1)),
        Video(file_path="q2.mp4", sha256="q2", scheduled_at=now - timedelta(hours=1)),
        Video(file_path="q3.mp4", sha256="q3", scheduled_at=now - timedelta(hours=1)),
    ])
    session.commit()

    posted = []
    monkeypatch.setattr(scheduler, "post_to_instagram", lambda s, v: posted.append(v))
    # A limit of 0 (posting paused) is already exceeded by the posts above.
    scheduler.post_due_videos(session, max_posts_per_day=0)

    assert posted == []
