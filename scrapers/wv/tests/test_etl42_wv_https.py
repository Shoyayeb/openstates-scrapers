"""LawSignals ETL-42: www.wvlegislature.gov no longer answers on port 80."""
from wv.bills import WVBillScraper
from wv.events import INTERIMS_URL, WVEventScraper
from wv.https import HttpsOnlyMixin, to_https


def test_http_legislature_urls_become_https():
    assert (
        to_https("http://www.wvlegislature.gov/committees/senate/main.cfm")
        == "https://www.wvlegislature.gov/committees/senate/main.cfm"
    )
    assert to_https("HTTP://WVLegislature.gov/x") == "https://WVLegislature.gov/x"
    assert to_https("http://www.legis.state.wv.us/a") == "https://www.legis.state.wv.us/a"


def test_other_urls_are_left_alone():
    for url in (
        "https://www.wvlegislature.gov/Bill_Status/Bills_all_bills.cfm",
        "http://example.com/http://www.wvlegislature.gov/",
    ):
        assert to_https(url) == url


def test_a_lookalike_host_keeps_its_own_name():
    # only the scheme changes, so nothing is ever sent to a different host
    assert (
        to_https("http://www.wvlegislature.gov.example/")
        == "https://www.wvlegislature.gov.example/"
    )


def test_both_scrapers_rewrite_every_request():
    assert issubclass(WVEventScraper, HttpsOnlyMixin)
    assert issubclass(WVBillScraper, HttpsOnlyMixin)
    assert WVEventScraper.__mro__.index(HttpsOnlyMixin) < [
        c.__name__ for c in WVEventScraper.__mro__
    ].index("Scraper")
    assert INTERIMS_URL.startswith("https://")


def test_the_mixin_hands_https_to_the_next_request():
    seen = []

    class Base:
        def request(self, method, url, *a, **k):
            seen.append((method, url))

    class S(HttpsOnlyMixin, Base):
        pass

    S().request("GET", "http://www.wvlegislature.gov/committees/House/main.cfm")
    assert seen == [("GET", "https://www.wvlegislature.gov/committees/House/main.cfm")]
