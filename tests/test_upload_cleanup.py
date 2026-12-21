from types import SimpleNamespace

from backend import instagram
from backend.models import Video


def test_upload_copy_is_removed_after_publish(monkeypatch, tmp_path):
    monkeypatch.setattr(instagram, "SERVE_DIR", tmp_path)
    copy = tmp_path / "abc.mp4"

    def fake_local(path):
        copy.write_bytes(b"video")
        return f"http://127.0.0.1:1234/{copy.name}"

    def fake_post(url, data=None, params=None, timeout=None):
        return SimpleNamespace(json=lambda: {"id": "id1"}, raise_for_status=lambda: None)

    def fake_get(url, params=None, timeout=None):
        return SimpleNamespace(json=lambda: {"status_code": "FINISHED"})

    monkeypatch.setattr(instagram, "_local_http_url", fake_local)
    monkeypatch.setattr(instagram.keyring, "get_password", lambda *a, **k: "token")
    monkeypatch.setattr(instagram.requests, "post", fake_post)
    monkeypatch.setattr(instagram.requests, "get", fake_get)

    session = SimpleNamespace(settings={"instagram_user_id": "1"})
    instagram.post_to_instagram(session, Video(file_path="a.mp4", title="t", description=""))

    assert not copy.exists()
