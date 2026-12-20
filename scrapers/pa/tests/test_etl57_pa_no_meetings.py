"""LawSignals ETL-57: no scheduled meetings is empty; an unknown page still fails."""
import pytest
from openstates.exceptions import EmptyScrape
from pa.events import PAEventScraper


class _Resp:
    def __init__(self, text):
        self.text = text


def events(monkeypatch, pages):
    scraper = PAEventScraper.__new__(PAEventScraper)
    queue = iter(pages)
    monkeypatch.setattr(scraper, "get", lambda *a, **k: _Resp(next(queue)), raising=False)
    return list(scraper.scrape())


SENATE = "<p>There are currently no Committee meetings scheduled.</p>"
HOUSE = "<p>There are currently no meetings scheduled.</p>"


def test_both_pages_empty(monkeypatch):
    with pytest.raises(EmptyScrape):
        events(monkeypatch, [SENATE, HOUSE])


def test_a_page_without_the_sentence_is_not_called_empty(monkeypatch):
    # openstates then raises "no objects returned", as before.
    assert events(monkeypatch, [SENATE, "<p>New layout</p>"]) == []
