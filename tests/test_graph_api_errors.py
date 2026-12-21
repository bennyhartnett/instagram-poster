from types import SimpleNamespace

import pytest

from backend import instagram
from backend.models import Video


def test_api_error_message_is_reported(monkeypatch):
    def fake_post(url, data=None, params=None, timeout=None):
        return SimpleNamespace(json=lambda: {"id": "c1"}, raise_for_status=lambda: None)

    def fake_get(url, params=None, timeout=None):
        return SimpleNamespace(json=lambda: {"error": {"message": "Session has expired"}})

    monkeypatch.setattr(instagram, "_local_http_url", lambda p: "http://127.0.0.1:1/x.mp4")
    monkeypatch.setattr(instagram.keyring, "get_password", lambda *a, **k: "token")
    monkeypatch.setattr(instagram.requests, "post", fake_post)
    monkeypatch.setattr(instagram.requests, "get", fake_get)

    session = SimpleNamespace(settings={"instagram_user_id": "1"})
    with pytest.raises(RuntimeError, match="Session has expired"):
        instagram.post_to_instagram(session, Video(file_path="a.mp4", title="t", description=""))
