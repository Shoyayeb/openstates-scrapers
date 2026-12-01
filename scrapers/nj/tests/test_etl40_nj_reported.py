"""LawSignals ETL-40: every NJ committee report is a committee passage."""
import pytest

from nj.actions import Categorizer
from nj.bills import NJBillScraper

REPORTED = [
    "Reported from Senate Committee, 2nd Reading",
    "Reported from Senate Committee with Amendments, 2nd Reading",
    "Reported from Senate Committee as a Substitute, 2nd Reading",
    "Reported from Assembly Committee as a Substitute, 2nd Reading",
    "Reported from Assembly Comm. as a Substitute, 2nd Reading",
    "Reported out of Assembly Committee, 2nd Reading",
    "Reported out of Assembly Comm. with Amendments, 2nd Reading",
    "Reported out of Asm. Comm. with Amendments, and Referred to Assembly Appropriations Committee",
    "Reported as an Assembly Committee Substitute and Referred to Assembly Appropriations Committee",
]


@pytest.mark.parametrize("text", REPORTED)
def test_reported_is_committee_passage(text):
    assert "committee-passage" in Categorizer().categorize(text)["classification"]


def test_second_reading_is_kept_beside_it():
    # The production data fix for A 2774 holds {reading-2, committee-passage};
    # an incoming {reading-2} alone would overwrite it.
    cls = Categorizer().categorize("Reported from Assembly Comm. as a Substitute, 2nd Reading")
    assert sorted(cls["classification"]) == ["committee-passage", "reading-2"]


def test_not_reported_is_not_a_committee_passage():
    for text in (
        "Not reported out of Assembly Committee with substitute Assembly Housing Committee",
        "Not reported out of Assembly Committee with amendment Assembly Labor Committee",
    ):
        assert "committee-passage" not in Categorizer().categorize(text)["classification"]


def test_mdb_substitute_codes_are_committee_passage():
    for code in ("REP/ACS 2RA", "REP/SCS 2RS"):
        assert NJBillScraper._actions[code][1] == "committee-passage"
