"""LawSignals ETL-42: a vote with no motion text skips that vote, not the run."""
import lxml.html
from openstates.scrape import Bill

from sc.bills import SCBillScraper

VURL = "https://www.scstatehouse.gov/votehistory.php?type=BILL&session=126&bill_number=688"


def td(html):
    return lxml.html.fragment_fromstring(f"<td>{html}</td>")


def row(motion_html, key):
    counts = [td(n) for n in ("30", "10", "2", "1", "0", "0", "43")]
    return [
        td("5/14/2026 11:02 AM"),
        td(motion_html),
        td(f'<a href="https://www.scstatehouse.gov/votehistory.php?KEY={key}">[S] RC</a>'),
        *counts,
        td("<span>Passed</span>"),
    ]


def scraper(rows):
    s = SCBillScraper.__new__(SCBillScraper)
    s._seen_vote_ids = set()
    s._vote_reports = {"126": {"S 688": rows}}
    s.warnings = []
    s.warning = lambda msg, *a: s.warnings.append(msg % a if a else msg)
    s.scrape_rollcall = lambda vote, url: None
    return s


def bill():
    return Bill("S 688", legislative_session="2025-2026", chamber="upper", title="t")


def test_an_empty_motion_skips_only_that_vote():
    s = scraper([row("", 1), row("<span>Third Reading</span>", 2)])
    votes = list(s.scrape_vote_history(bill(), VURL))
    assert [v.motion_text for v in votes] == ["Third Reading"]
    assert any("no motion text" in w for w in s.warnings)


def test_every_vote_that_is_kept_validates():
    s = scraper([row("<span> Second Reading </span>", 3)])
    (vote,) = s.scrape_vote_history(bill(), VURL)
    assert vote.motion_text == "Second Reading"
    vote.validate()
