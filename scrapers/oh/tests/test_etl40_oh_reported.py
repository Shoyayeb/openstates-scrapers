"""LawSignals ETL-40: an OH committee report is a committee passage."""
import pytest

from oh.actions import OHCategorizer


@pytest.mark.parametrize(
    "text",
    [
        "Reported",
        "Reported - Substitute",
        "Reported - Amended",
        "Reported - Re-referred to Arts, Athletics, and Tourism",
        "Reported - Substitute - Re-referred to Rules and Reference",
    ],
)
def test_reported_is_committee_passage(text):
    assert "committee-passage" in OHCategorizer().categorize(text)["classification"]


def test_conference_report_is_not():
    assert "committee-passage" not in OHCategorizer().categorize(
        "Conference report agreed to"
    )["classification"]
