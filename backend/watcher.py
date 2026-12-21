"""Folder watching and hashing utilities."""
import hashlib
import pathlib
import time
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

from .models import Video


class FolderHandler(FileSystemEventHandler):
    """Handle new files appearing in the watch folder."""

    def __init__(self, session):
        super().__init__()
        self.session = session

    def on_created(self, event):
        if event.is_directory:
            return
        self._add(pathlib.Path(event.src_path))

    def on_moved(self, event):
        if event.is_directory:
            return
        self._add(pathlib.Path(event.dest_path))

    def _add(self, path: pathlib.Path) -> None:
        if path.suffix.lower() not in {".mp4", ".mov", ".mkv"}:
            return
        if not _wait_until_complete(path):
            return
        sha256 = _hash_file(path)
        if not self.session.query(Video).filter_by(sha256=sha256).first():
            self.session.add(Video(file_path=str(path), sha256=sha256))
            self.session.commit()


def _hash_file(path: pathlib.Path, chunk_size: int = 8192) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for blk in iter(lambda: f.read(chunk_size), b""):
            h.update(blk)
    return h.hexdigest()


def _wait_until_complete(path: pathlib.Path, interval: float = 1.0, timeout: float = 600.0) -> bool:
    """Wait until ``path`` stops growing. False if it vanished or never settled."""
    deadline = time.monotonic() + timeout
    last_size = -1
    while time.monotonic() < deadline:
        try:
            size = path.stat().st_size
        except FileNotFoundError:
            return False
        if size == last_size:
            return True
        last_size = size
        time.sleep(interval)
    return False


def start_watcher(folder: str, session) -> Observer:
    """Start an Observer thread watching the given folder."""
    handler = FolderHandler(session)

    # Pick up videos that arrived while the app was closed.
    for path in sorted(pathlib.Path(folder).iterdir()):
        if path.is_file() and not session.query(Video).filter_by(file_path=str(path)).first():
            handler._add(path)

    obs = Observer()
    obs.schedule(handler, folder, recursive=False)
    obs.daemon = True
    obs.start()
    return obs
