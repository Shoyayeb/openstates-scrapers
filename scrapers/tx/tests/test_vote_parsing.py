import collections
import datetime
import os

import unittest
import lxml.html

from tx import votes

here = os.path.dirname(__file__)


def load_fixture(path):
    return lxml.html.fromstring(open(os.path.join(here, "fixtures", path)).read())


class TestVoteParsing(unittest.TestCase):
    def test_roll_call(self):
        html = load_fixture("roll_call_vote.html")
        mv = votes.MaybeVote(html.xpath('//div[contains(., "Yeas")]')[0])
        self.assertEqual(mv.bill_id, "SR 3")
        self.assertEqual(mv.chamber, "upper")
        self.assertEqual(mv.yeas, 29)
        self.assertEqual(mv.nays, 2)
        self.assertEqual(mv.present, 1)
        self.assertTrue(mv.is_valid)
        self.assertFalse(mv.is_amendment)

    def test_roll_call_voters_and_counts(self):
        # trimmed from 89RDAY45FINAL
        html = lxml.html.fromstring(
            "<div>"
            '<div class="textpara">SB 503 was read third time.</div><br>'
            '<div class="textpara">SB 503 was passed by (Record 211): '
            "2 Yeas, 1 Nays, 1 Present, not voting.</div><br>"
            '<div class="textpara">Yeas — Alders; Allen.</div><br>'
            '<div class="textpara">Nays — Cain.</div><br>'
            '<div class="textpara">Present, not voting — Mr. Speaker(C).</div><br>'
            '<div class="textpara">Absent, Excused — Cole; Collier.</div><br>'
            '<div class="textpara">Absent — Anchía.</div><br>'
            '<div class="textpara">HB 120 was read third time.</div>'
            "</div>"
        )
        (vote,) = votes.record_votes_with_yeas(html, "89R", "lower", set(), "Burrows")
        counts = {c["option"]: c["value"] for c in vote.counts}
        voters = collections.defaultdict(list)
        for v in vote.votes:
            voters[v["option"]].append(v["voter_name"])
        self.assertEqual(voters["not voting"], ["Burrows"])
        self.assertEqual(voters["absent"], ["Cole", "Collier", "Anchía"])
        self.assertEqual(counts["absent"], 3)
        self.assertEqual(vote.motion_classification, ["passage"])

    def test_failed_of_adoption(self):
        html = lxml.html.fromstring(
            '<div class="textpara">SJR 35 failed of adoption (not receiving the '
            "necessary two-thirds vote) by (Record 2041): 88 Yeas, 0 Nays, 54 "
            "Present, not voting.</div>"
        )
        self.assertFalse(votes.MaybeVote(html).passed)



class TestJournalDateRange(unittest.TestCase):
    def test_future_session_has_no_range(self):
        # 90R marked active for pre-filing in Dec 2026, convenes Jan 2027
        today = datetime.datetime(2026, 12, 8, 15, 30)
        self.assertIsNone(votes.get_journal_date_range("2027-01-12", today))

    def test_current_session_runs_through_today(self):
        today = datetime.datetime(2027, 3, 1, 15, 30)
        self.assertEqual(
            votes.get_journal_date_range("2027-01-12", today),
            (datetime.datetime(2027, 1, 12), datetime.datetime(2027, 3, 1)),
        )

    def test_session_starting_today(self):
        today = datetime.datetime(2027, 1, 12, 8, 0)
        self.assertEqual(
            votes.get_journal_date_range("2027-01-12", today),
            (datetime.datetime(2027, 1, 12), datetime.datetime(2027, 1, 12)),
        )

    def test_prior_year_session_runs_through_dec_31(self):
        today = datetime.datetime(2026, 12, 8)
        self.assertEqual(
            votes.get_journal_date_range("2025-08-15", today),
            (datetime.datetime(2025, 8, 15), datetime.datetime(2025, 12, 31)),
        )

    def test_unknown_start_date_uses_jan_1(self):
        today = datetime.datetime(2026, 12, 8, 15, 30)
        self.assertEqual(
            votes.get_journal_date_range(None, today),
            (datetime.datetime(2026, 1, 1), datetime.datetime(2026, 12, 8)),
        )



class TestNoJournalsIsEmpty(unittest.TestCase):
    start = datetime.datetime(2027, 1, 12)

    def test_first_days_without_a_journal_are_empty(self):
        today = datetime.datetime(2027, 1, 14)
        self.assertTrue(votes.no_journals_is_empty([], None, self.start, today))

    def test_a_published_journal_is_never_empty(self):
        today = datetime.datetime(2027, 1, 14)
        self.assertFalse(
            votes.no_journals_is_empty(["90RDAY01FINAL.HTM"], None, self.start, today)
        )

    def test_no_journal_a_month_in_fails_loudly(self):
        today = datetime.datetime(2027, 2, 11)
        self.assertFalse(votes.no_journals_is_empty([], None, self.start, today))

    def test_url_match_run_is_not_softened(self):
        today = datetime.datetime(2027, 1, 14)
        self.assertFalse(votes.no_journals_is_empty([], "DAY02", self.start, today))


if __name__ == "__main__":
    unittest.main()
