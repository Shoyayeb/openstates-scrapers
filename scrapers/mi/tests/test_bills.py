import unittest
from unittest import mock

import lxml.html

from mi.bills import MIBillScraper, categorize_action, substitute_link


SEARCH_RESULTS_WITH_DUPLICATE_BILL = """
<html><body>
  <div class="tableScrollWrapper">
    <table><tbody>
      <tr><td><a href="/Home/GetObject?objectName=2025-HB-4841">HB 4841 of 2025</a></td></tr>
      <tr><td><a href="/Home/GetObject?objectName=2025-HB-4842">HB 4842 of 2025</a></td></tr>
      <tr><td><a href="/Home/GetObject?objectName=2025-HB-4841">HB 4841 of 2025</a></td></tr>
    </tbody></table>
  </div>
</body></html>
"""


class TestMIBillScraper(unittest.TestCase):
    def test_scrape_skips_duplicate_bill_urls_from_search_results(self):
        scraper = MIBillScraper.__new__(MIBillScraper)
        scraper.get = mock.Mock(
            return_value=mock.Mock(content=SEARCH_RESULTS_WITH_DUPLICATE_BILL)
        )
        scraper.scrape_bill = mock.Mock(return_value=[])

        list(scraper.scrape("2025-2026"))

        self.assertEqual(scraper.scrape_bill.call_count, 2)
        self.assertEqual(
            [call.args[2] for call in scraper.scrape_bill.call_args_list],
            [
                "https://legislature.mi.gov/Bills/Bill?ObjectName=2025-HB-4841",
                "https://legislature.mi.gov/Bills/Bill?ObjectName=2025-HB-4842",
            ],
        )


class TestSubstituteLink(unittest.TestCase):
    def link(self, cell):
        row = f"<table><tr><td>4/30/2025</td><td>HJ 41</td><td>{cell}</td></tr></table>"
        return substitute_link(lxml.html.fromstring(row).xpath("//tr")[0])

    def test_the_committee_is_not_the_substitute(self):
        # HB 4101 of 2025, 30 April 2025
        self.assertEqual(
            self.link(
                "reported with recommendation for referral to Committee on "
                "<a href='/Committees/CBR?committeeID=1980'>Rules</a> with "
                "<a href='/Home/GetObject?objectName=2025-HCVBH-4101-0N495.pdf'>substitute (H-1)</a>"
            ),
            "/Home/GetObject?objectName=2025-HCVBH-4101-0N495.pdf",
        )

    def test_the_usual_row_links_the_substitute_alone(self):
        self.assertEqual(
            self.link(
                "<a href='/Home/GetObject?objectName=2025-HCVBH-4101-0O3310.pdf'>substitute (H-1) adopted</a>"
            ),
            "/Home/GetObject?objectName=2025-HCVBH-4101-0O3310.pdf",
        )

    def test_a_committee_alone_is_no_version(self):
        self.assertIsNone(
            self.link("referred to <a href='/Committees/CBR?committeeID=1980'>Rules</a>")
        )


class TestCategorizeAction(unittest.TestCase):
    def test_supermajority_passage_is_passage(self):
        for text in (
            "passed by 3/4 vote; given immediate effect Roll Call #432 Yeas 92 "
            "Nays 8 Excused 0 Not Voting 10",
            "PASSED BY 3/4 VOTE ROLL CALL # 49 YEAS 34 NAYS 1 EXCUSED 2 NOT VOTING 0",
            "passed by 2/3 vote; given immediate effect Roll Call #10",
        ):
            self.assertEqual(categorize_action(text), "passage", text)

    def test_other_chamber_echo_stays_unclassified(self):
        for text in (
            "PASSED BY HOUSE BY 3/4 VOTE WITHOUT AMENDMENT WITH IMMEDIATE EFFECT",
            "PASSED BY HOUSE WITH SUBSTITUTE (H-1)",
            "passed by senate with immediate effect",
        ):
            self.assertIsNone(categorize_action(text), text)

    def test_plain_passage_unchanged(self):
        self.assertEqual(
            categorize_action("passed; given immediate effect Roll Call #392"),
            "passage",
        )


if __name__ == "__main__":
    unittest.main()
