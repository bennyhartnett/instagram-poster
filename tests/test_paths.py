import sys
from pathlib import Path

from backend import paths


def test_app_dir_is_project_root():
    assert paths.app_dir() == Path(paths.__file__).resolve().parent.parent


def test_app_dir_is_exe_folder_when_frozen(monkeypatch, tmp_path):
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(tmp_path / "IGScheduler.exe"))
    assert paths.app_dir() == tmp_path.resolve()
