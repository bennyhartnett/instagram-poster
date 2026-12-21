import hashlib
from types import SimpleNamespace

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend import watcher
from backend.models import Base, Video


def create_session():
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine)()


def test_waits_until_file_is_fully_written(monkeypatch, tmp_path):
    session = create_session()
    path = tmp_path / "clip.mp4"
    path.write_bytes(b"first-half")
    pending = [b"-second-half"]

    def fake_sleep(_):
        # Simulate the copy still running during the first check.
        if pending:
            with path.open("ab") as f:
                f.write(pending.pop())

    monkeypatch.setattr(watcher.time, "sleep", fake_sleep)
    handler = watcher.FolderHandler(session)
    handler.on_created(SimpleNamespace(src_path=str(path), is_directory=False))

    video = session.query(Video).one()
    assert video.sha256 == hashlib.sha256(b"first-half-second-half").hexdigest()
