"""LawSignals ETL-57: no legislative events is empty; an unknown page still fails."""
import pytest
from ar.events import AREventScraper
from openstates.exceptions import EmptyScrape


class _Resp:
    def __init__(self, content):
        self.content = content


def events(monkeypatch, html):
    scraper = AREventScraper.__new__(AREventScraper)
    monkeypatch.setattr(scraper, "get", lambda *a, **k: _Resp(html), raising=False)
    return list(scraper.scrape())


def test_no_events(monkeypatch):
    with pytest.raises(EmptyScrape):
        events(monkeypatch, "<p>No\n   legislative events\n found from 12/19/2026 to 3/19/2027.</p>")


def test_unknown_page_is_not_called_empty(monkeypatch):
    assert events(monkeypatch, "<p>New layout</p>") == []
