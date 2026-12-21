from types import SimpleNamespace

from backend.instagram import _caption


def test_caption_joins_title_and_description():
    assert _caption(SimpleNamespace(title="Hi", description="More")) == "Hi\n\nMore"


def test_caption_skips_empty_parts():
    assert _caption(SimpleNamespace(title="Hi", description="")) == "Hi"
    assert _caption(SimpleNamespace(title="", description="More")) == "More"
    assert _caption(SimpleNamespace(title="", description="")) == ""
