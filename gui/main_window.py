"""Main application window."""
from datetime import datetime, timedelta, timezone
from pathlib import Path

from PySide6 import QtCore, QtWidgets
from send2trash import send2trash

from .widgets import VideoItemWidget

from backend.models import Video, utcnow
from backend.instagram import post_to_instagram
from .schedule_dialog import ScheduleDialog


class MainWindow(QtWidgets.QMainWindow):
    """Very small GUI showcasing the core workflow."""

    def __init__(self, session, scheduler, parent=None):
        super().__init__(parent)
        self.session = session
        self.scheduler = scheduler

        self.setWindowTitle("Instagram Scheduler")
        self.resize(800, 600)

        central = QtWidgets.QWidget(self)
        self.setCentralWidget(central)
        layout = QtWidgets.QVBoxLayout(central)

        self.tree = QtWidgets.QTreeWidget()
        self.tree.setHeaderLabels(["Title", "Status", "Scheduled", "Posted"])
        layout.addWidget(self.tree)

        btn_layout = QtWidgets.QHBoxLayout()
        self.btn_refresh = QtWidgets.QPushButton("Refresh")
        self.btn_schedule = QtWidgets.QPushButton("Schedule")
        self.btn_post_now = QtWidgets.QPushButton("Post Now")
        self.btn_delete = QtWidgets.QPushButton("Delete")
        btn_layout.addWidget(self.btn_refresh)
        btn_layout.addWidget(self.btn_schedule)
        btn_layout.addWidget(self.btn_post_now)
        btn_layout.addWidget(self.btn_delete)
        layout.addLayout(btn_layout)

        self.btn_refresh.clicked.connect(self.load_videos)
        self.btn_schedule.clicked.connect(self.schedule_selected)
        self.btn_post_now.clicked.connect(self.post_selected)
        self.btn_delete.clicked.connect(self.delete_selected)

        self.load_videos()

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def load_videos(self) -> None:
        """Populate the tree widget with current videos."""
        self.tree.clear()
        videos = self.session.query(Video).filter_by(is_active=True).all()
        for video in videos:
            if video.posted_at:
                status = "Posted"
            elif video.last_error:
                status = "Error"
            elif video.scheduled_at:
                status = "Scheduled"
            else:
                status = "Unscheduled"
            item = QtWidgets.QTreeWidgetItem([
                "",  # widget will be set below
                status,
                str(video.scheduled_at) if video.scheduled_at else "",
                str(video.posted_at) if video.posted_at else "",
            ])
            item.setData(0, QtCore.Qt.UserRole, video.id)
            if status == "Error":
                item.setToolTip(1, video.last_error)
            self.tree.addTopLevelItem(item)

            widget = VideoItemWidget(
                video.title or Path(video.file_path).name,
                video.file_path,
                self.tree,
            )
            self.tree.setItemWidget(item, 0, widget)

    def _current_video(self) -> Video | None:
        item = self.tree.currentItem()
        if not item:
            return None
        vid_id = item.data(0, QtCore.Qt.UserRole)
        return self.session.get(Video, vid_id)

    # ------------------------------------------------------------------
    # Slots
    # ------------------------------------------------------------------
    def schedule_selected(self) -> None:
        video = self._current_video()
        if not video:
            return
        dlg = ScheduleDialog(parent=self)
        if dlg.exec():
            template = dlg.schedule_template
            if template:
                # The dialog shows local times; the scheduler compares in UTC.
                now = datetime.now()
                local = datetime.combine(now.date(), template[0])
                if local <= now:
                    local += timedelta(days=1)
                video.scheduled_at = local.astimezone(timezone.utc).replace(tzinfo=None)
                video.last_error = None
                self.session.commit()
                self.load_videos()

    def post_selected(self) -> None:
        video = self._current_video()
        if not video:
            return
        if video.posted_at:
            QtWidgets.QMessageBox.information(
                self, "Already posted", "This video has already been posted."
            )
            return
        try:
            post_to_instagram(self.session, video)
            video.posted_at = utcnow()
            video.last_error = None
            self.session.commit()
        except Exception as exc:  # pragma: no cover - network errors
            video.last_error = str(exc)
            self.session.commit()
            QtWidgets.QMessageBox.warning(self, "Error", str(exc))
        self.load_videos()

    def delete_selected(self) -> None:
        video = self._current_video()
        if not video:
            return
        answer = QtWidgets.QMessageBox.question(
            self,
            "Delete video",
            f"Move {Path(video.file_path).name} to the Recycle Bin?",
        )
        if answer != QtWidgets.QMessageBox.StandardButton.Yes:
            return
        try:
            send2trash(video.file_path)
        except Exception as exc:  # pragma: no cover - OS errors
            QtWidgets.QMessageBox.warning(self, "Error", str(exc))
            return
        video.is_active = False
        self.session.commit()
        self.load_videos()

