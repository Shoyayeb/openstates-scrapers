"""LawSignals ETL-43: MA committee reports."""
from ma.actions import Categorizer


def classes(text):
    return set(Categorizer().categorize(text)["classification"])


def test_reported_from_a_committee_is_committee_passage():
    assert "committee-passage" in classes("Reported from the committee on Senate Ways and Means")
    assert "committee-passage" in classes(
        "Reported from the committee on Consumer Protection and Professional Licensure"
    )


def test_a_rules_committee_report_is_not():
    for text in (
        "Reported from the committee on House Rules",
        "Reported from the committee on Senate Rules",
        "Reported from the committee on Rules",
    ):
        assert "committee-passage" not in classes(text)
