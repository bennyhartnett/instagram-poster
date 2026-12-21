"""Where the app keeps its files."""
import sys
from pathlib import Path


def app_dir() -> Path:
    """Folder holding settings.json and project.db.

    For a PyInstaller build this is the executable's folder (the bundled
    sources live in a temp folder that is deleted on exit); otherwise it is
    the project root.
    """
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent
