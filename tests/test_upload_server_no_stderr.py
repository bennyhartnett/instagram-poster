import sys
import urllib.request

from backend import instagram


def test_upload_server_works_without_stderr(monkeypatch, tmp_path):
    video = tmp_path / "clip.mp4"
    video.write_bytes(b"video-bytes")
    monkeypatch.setattr(sys, "stderr", None)  # like a --windowed build

    try:
        url = instagram._local_http_url(str(video))
        with urllib.request.urlopen(url, timeout=5) as resp:
            assert resp.read() == b"video-bytes"
    finally:
        instagram.stop_http_server()
