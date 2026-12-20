from linguaflow.core import LANGUAGES, SYSTEM


def test_languages_and_safety():
    assert "Urdu" in LANGUAGES
    assert "Preserve the original meaning" in SYSTEM
    assert "Do not invent facts" in SYSTEM
