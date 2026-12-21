from types import SimpleNamespace

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend import watcher
from backend.models import Base, Video


def create_session():
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine)()


def test_on_moved_adds_renamed_video(tmp_path):
    session = create_session()
    final = tmp_path / "clip.mp4"
    final.write_text("data")

    handler = watcher.FolderHandler(session)
    event = SimpleNamespace(
        src_path=str(tmp_path / "clip.mp4.part"),
        dest_path=str(final),
        is_directory=False,
    )
    handler.on_moved(event)

    videos = session.query(Video).all()
    assert [v.file_path for v in videos] == [str(final)]
