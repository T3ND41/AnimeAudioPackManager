from core import episode_matcher as em


def test_conventions_match():
    refs = [em.parse_filename(n) for n in (
        "Naruto Shippuden - 001.mkv",
        "Naruto Shippuden Episode 1.mkv",
        "Naruto_Shippuden_S01E01.mkv",
    )]
    assert all(r.episode == 1 for r in refs), [(r.method, r.episode) for r in refs]
    assert refs[2].season == 1


def test_uncertain_is_never_auto_merged():
    r = em.parse_filename("some_random_name.mkv")
    assert r.episode is None and r.confidence == 0.0
    assert not r.needs_review


def test_duplicate_detection():
    refs = [em.parse_filename(n) for n in (
        "Show - 001.mkv", "Show S01E01.mkv", "Show - 002.mkv")]
    groups = em.group_duplicates(refs)
    assert len(groups) == 1 and len(groups[0]) == 2


def test_cross_source_fuzzy_match():
    a = [em.parse_filename("Naruto Shippuden - 001.mkv")]
    b = [em.parse_filename("Naruto Shippuden Episode 1.mkv")]
    matches = em.match_across_sources(a, b)
    assert matches and matches[0][0].episode == 1 and matches[0][1].episode == 1