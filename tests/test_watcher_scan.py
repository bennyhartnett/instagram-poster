from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend import watcher
from backend.models import Base, Video


def create_session():
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine)()


class DummyObserver:
    daemon = False

    def schedule(self, handler, path, recursive=False):
        pass

    def start(self):
        pass


def test_existing_videos_are_added_on_start(monkeypatch, tmp_path):
    session = create_session()
    (tmp_path / "old.mp4").write_text("video")
    (tmp_path / "notes.txt").write_text("not a video")
    monkeypatch.setattr(watcher, "Observer", DummyObserver)
    monkeypatch.setattr(watcher.time, "sleep", lambda s: None)

    watcher.start_watcher(str(tmp_path), session)

    assert [v.file_path for v in session.query(Video)] == [str(tmp_path / "old.mp4")]
