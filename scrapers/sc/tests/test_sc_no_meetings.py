"""LawSignals: no scheduled meetings is empty; an unknown page still fails."""
import pytest
from openstates.exceptions import EmptyScrape
from sc.events import SCEventScraper


class _Resp:
    def __init__(self, text):
        self.text = text


def events(monkeypatch, pages):
    scraper = SCEventScraper.__new__(SCEventScraper)
    queue = iter(pages)
    monkeypatch.setattr(scraper, "get", lambda *a, **k: _Resp(next(queue)), raising=False)
    return list(scraper.scrape())


EMPTY = (
    '<html><body><div id="contentsection">'
    '<ul><span>Monday, December 28, 2026</span><br>'
    "<div>No Meetings Scheduled.</div></ul>"
    '<ul><span>Tuesday, December 29, 2026</span><br>'
    "<div>No Meetings Scheduled.</div></ul>"
    "</div></body></html>"
)
NEW_LAYOUT = '<html><body><div id="contentsection"><p>New layout</p></div></body></html>'


def test_all_three_pages_empty(monkeypatch):
    with pytest.raises(EmptyScrape):
        events(monkeypatch, [EMPTY, EMPTY, EMPTY])


def test_a_page_without_the_sentence_is_not_called_empty(monkeypatch):
    # The new layout page then fails in the old parser, as before.
    with pytest.raises(Exception) as exc:
        events(monkeypatch, [EMPTY, EMPTY, NEW_LAYOUT])
    assert not isinstance(exc.value, EmptyScrape)
