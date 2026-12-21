"""Entry point for the desktop application."""
from PySide6 import QtWidgets


def _graceful_shutdown(app: QtWidgets.QApplication, sched, observer) -> None:
    """Connect clean-up handlers to the Qt application."""
    def _on_quit():
        if sched:
            sched.shutdown(wait=False)
        if observer:
            observer.stop()
            observer.join()
        stop_http_server()

    app.aboutToQuit.connect(_on_quit)


from backend import db, models, watcher, scheduler
from backend.instagram import stop_http_server
from backend.paths import app_dir
from gui.main_window import MainWindow


def main() -> None:
    # Initialize database
    models.Base.metadata.create_all(db.ENGINE)
    session = next(db.get_session())

    # Load settings
    import json
    from pathlib import Path
    settings_path = app_dir() / "settings.json"
    with settings_path.open("r", encoding="utf-8") as f:
        settings = json.load(f)
    session.settings = settings

    # Start folder watcher
    watch_folder = settings.get("watch_folder")
    if watch_folder and Path(watch_folder).is_dir():
        observer = watcher.start_watcher(watch_folder, session)
    else:
        if watch_folder:
            print(f"Watch folder not found, not watching: {watch_folder}")
        observer = None

    sched = scheduler.create_scheduler(
        session,
        settings.get("max_posts_per_day", 25),
        settings.get("metrics_refresh_minutes", 30),
    )

    app = QtWidgets.QApplication([])
    _graceful_shutdown(app, sched, observer)
    win = MainWindow(session, sched)
    win.show()
    app.exec()


if __name__ == "__main__":
    main()
