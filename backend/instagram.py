"""Minimal Instagram Graph API helper."""
from __future__ import annotations

import functools
import hashlib
import http.server
import shutil
import socketserver
import tempfile
import threading
import time
from pathlib import Path

import keyring
import requests

from .models import Video

API = "https://graph.facebook.com/v21.0"
PROCESSING_TIMEOUT = 600  # seconds to wait for Instagram to process a video

# ---------------------------------------------------------------------------
# Local HTTP server to expose files to the Instagram API
# ---------------------------------------------------------------------------
SERVE_DIR = Path(tempfile.gettempdir()) / "ig_uploads"
_SERVER: socketserver.TCPServer | None = None
_THREAD: threading.Thread | None = None
_PORT: int | None = None


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    """File handler that doesn't log requests.

    Windowed builds have no stderr, so the default per-request log line
    would raise and abort the request.
    """

    def log_message(self, format, *args):  # noqa: A002 - base class signature
        pass


def start_http_server(port: int = 0) -> int:
    """Start a background HTTP server serving ``SERVE_DIR``."""
    global _SERVER, _THREAD, _PORT
    if _SERVER:
        return _PORT or 0

    SERVE_DIR.mkdir(parents=True, exist_ok=True)
    handler = functools.partial(_QuietHandler, directory=str(SERVE_DIR))
    _SERVER = http.server.ThreadingHTTPServer(("127.0.0.1", port), handler)
    _PORT = _SERVER.server_address[1]
    _THREAD = threading.Thread(target=_SERVER.serve_forever, daemon=True)
    _THREAD.start()
    return _PORT


def stop_http_server() -> None:
    """Stop the background HTTP server if running."""
    global _SERVER, _THREAD, _PORT
    if _SERVER:
        _SERVER.shutdown()
        _SERVER.server_close()
        _SERVER = None
        _THREAD = None
        _PORT = None


def _local_http_url(file_path: str) -> str:
    """Copy ``file_path`` to ``SERVE_DIR`` and return an accessible URL."""
    port = start_http_server()

    src = Path(file_path)
    with src.open("rb") as f:
        sha = hashlib.file_digest(f, "sha256").hexdigest()
    dest = SERVE_DIR / f"{sha}{src.suffix}"
    if not dest.exists():
        shutil.copy2(src, dest)

    return f"http://127.0.0.1:{port}/{dest.name}"


def _caption(video) -> str:
    """Join title and description, skipping whichever is empty."""
    return "\n\n".join(part for part in (video.title, video.description) if part)


def _graph_error(body) -> str:
    """Return the readable message from a Graph API error response."""
    if isinstance(body, dict) and isinstance(body.get("error"), dict):
        return body["error"].get("message") or "Instagram API error"
    return "Unexpected response from Instagram"


def post_to_instagram(session, video):
    token = keyring.get_password("ig_scheduler", "long_lived_token")
    user_id = session.settings.get("instagram_user_id", "")
    if not token or not user_id:
        raise RuntimeError("Instagram credentials not configured")

    video_url = _local_http_url(video.file_path)
    r = requests.post(
        f"{API}/{user_id}/media",
        data={
            "video_url": video_url,
            "caption": _caption(video),
            "published": "false",
        },
        params={"access_token": token},
        timeout=300,
    )
    r.raise_for_status()
    container_id = r.json()["id"]

    deadline = time.monotonic() + PROCESSING_TIMEOUT
    while True:
        body = requests.get(
            f"{API}/{container_id}",
            params={"fields": "status_code", "access_token": token},
            timeout=30,
        ).json()
        if "status_code" not in body:
            raise RuntimeError(_graph_error(body))
        status = body["status_code"]
        if status == "FINISHED":
            break
        elif status == "ERROR":
            raise RuntimeError("IG processing failed")
        if time.monotonic() > deadline:
            raise TimeoutError("IG processing did not finish in time")
        time.sleep(10)

    r = requests.post(
        f"{API}/{user_id}/media_publish",
        data={"creation_id": container_id},
        params={"access_token": token},
        timeout=60,
    )
    r.raise_for_status()
    video.insta_media_id = r.json()["id"]

    # Instagram has fetched the file by now, so drop our temporary copy.
    (SERVE_DIR / video_url.rsplit("/", 1)[-1]).unlink(missing_ok=True)


def refresh_metrics(session):
    token = keyring.get_password("ig_scheduler", "long_lived_token")
    if not token:
        return
    vids = session.query(Video).filter(Video.insta_media_id.isnot(None)).all()
    for v in vids:
        try:
            r = requests.get(
                f"{API}/{v.insta_media_id}",
                params={"fields": "like_count,comments_count,video_view_count", "access_token": token},
                timeout=30,
            ).json()
        except (requests.RequestException, ValueError):
            continue
        v.likes = r.get("like_count", 0)
        v.comments = r.get("comments_count", 0)
        v.views = r.get("video_view_count", 0)
    session.commit()
