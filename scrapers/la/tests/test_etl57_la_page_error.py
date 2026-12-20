"""LawSignals ETL-57: a "Page Error" page is asked for again, never read as links."""
import lxml.html
import pytest
from la import bills
from la.bills import LABillScraper, LAPageError

ERROR = "<html><head><title>\n Page Error\n</title></head><a>x</a><a href='Bios.aspx'>L</a></html>"
GOOD = "<html><head><title>Digests - HB1182</title></head><a href='ViewDocument.aspx?d=1'>D</a></html>"


def scraper_for(monkeypatch, pages):
    scraper = LABillScraper.__new__(LABillScraper)
    scraper.cache_write_only = False
    asked = []
    queue = iter(pages)

    def lxmlize(url):
        asked.append(scraper.cache_write_only)
        return lxml.html.fromstring(next(queue))

    monkeypatch.setattr(scraper, "lxmlize", lxmlize, raising=False)
    monkeypatch.setattr(scraper, "warning", lambda *a: None, raising=False)
    monkeypatch.setattr(bills.time, "sleep", lambda s: None)
    return scraper, asked


def test_retry_goes_past_the_cache(monkeypatch):
    scraper, asked = scraper_for(monkeypatch, [ERROR, GOOD])
    assert [a.text for a in scraper.scrape_bare_page("u")] == ["D"]
    assert asked == [False, True]
    assert scraper.cache_write_only is False


def test_a_lasting_page_error_raises(monkeypatch):
    scraper, asked = scraper_for(monkeypatch, [ERROR] * 3)
    with pytest.raises(LAPageError):
        scraper.scrape_bare_page("u")
    assert len(asked) == 3


def test_a_bill_with_a_page_error_is_skipped_not_fatal(monkeypatch):
    scraper, _ = scraper_for(monkeypatch, [ERROR] * 3)
    assert list(scraper.scrape_bill_page("lower", "2026", "u", "HB")) == []
