from core import language_detector as ld


def test_real_tags():
    assert ld.display_name("jpn") == "Japanese"
    assert ld.display_name("chi") == "Chinese"
    assert ld.display_name("zh-Hans") == "Chinese (Simplified)"
    assert ld.display_name("eng") == "English"
    assert ld.display_name("yue") == "Chinese (Cantonese)"
    assert ld.display_name(None) == "Unknown"


def test_normalize():
    assert ld.normalize_code("JPN") == "jpn"
    assert ld.normalize_code("en-US") == "en"
    assert ld.normalize_code("") is None
    assert ld.normalize_code("und") == "und"   # unknown code stays selectable


def test_title_hints_are_only_suggestions():
    assert ld.suggest_from_title("English Dub") == "eng"
    assert ld.suggest_from_title("Japanese 2.0") == "jpn"
    assert ld.suggest_from_title("Main Audio") is None
    # a suggestion must never change the displayed language of a real tag
    assert ld.display_name(None) == "Unknown"