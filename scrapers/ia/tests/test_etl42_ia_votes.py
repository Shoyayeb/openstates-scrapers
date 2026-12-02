"""LawSignals ETL-42: IA votes for a prefiling General Assembly."""
from datetime import datetime, timedelta, timezone

from ia import Iowa
from ia.votes import SITE_IDS, IAVoteScraper

CT = timezone(timedelta(hours=-5))


def scraper():
    s = IAVoteScraper.__new__(IAVoteScraper)
    s.jurisdiction = Iowa()
    s.logger = __import__("logging").getLogger("t")
    return s


def test_every_active_session_has_a_site_id():
    for session in Iowa.legislative_sessions:
        if session.get("active"):
            assert session["identifier"] in SITE_IDS


def test_a_journal_before_the_session_starts_is_skipped():
    s = scraper()
    assert s.before_session("2027-2028", datetime(2026, 10, 2, tzinfo=CT))
    assert not s.before_session("2027-2028", datetime(2027, 1, 12, tzinfo=CT))
    assert not s.before_session("2025-2026", datetime(2026, 3, 2, tzinfo=CT))
