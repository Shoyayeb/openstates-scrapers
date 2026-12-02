"""LawSignals ETL-41: the NY listing no longer returns full bills."""
import os

os.environ.setdefault("NEW_YORK_API_KEY", "test")

from ny.apiclient import OpenLegislationAPIClient  # noqa: E402
from ny.bills import NYBillScraper  # noqa: E402


class FakeClient:
    def __init__(self):
        self.calls = []

    def get(self, resource, **kw):
        self.calls.append((resource, kw))
        if resource == "bills":
            if kw["offset"] > 1:
                return {"responseType": "empty list", "offsetStart": 0, "offsetEnd": 0}
            items = [{"session": 2025, "printNo": "S11"}, {"session": 2025, "printNo": "A5"}]
            return {"responseType": "bill-info list", "offsetStart": 1, "offsetEnd": 2,
                    "result": {"items": items}}
        if resource == "bill":
            return {"result": {"printNo": kw["bill_id"], "full": True}}
        raise AssertionError(resource)


def test_the_listing_sends_no_full_flag():
    assert "full" not in OpenLegislationAPIClient.resources["bills"]


def test_a_session_scrape_fetches_each_listed_bill():
    scraper = NYBillScraper.__new__(NYBillScraper)
    scraper.api_client = FakeClient()
    scraper.logger = __import__("logging").getLogger("t")
    bills = list(scraper._generate_bills("2025-2026"))
    assert [b["printNo"] for b in bills] == ["S11", "A5"]
    assert all(b["full"] for b in bills)
    assert "full" not in scraper.api_client.calls[0][1]
    fetched = [kw["bill_id"] for r, kw in scraper.api_client.calls if r == "bill"]
    assert fetched == ["S11", "A5"]
