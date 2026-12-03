"""LawSignals ETL-43: actions arrive with a leading CRLF."""
from il.bills import _categorize_action


def test_do_pass_with_a_leading_crlf_is_committee_passage():
    cls, orgs = _categorize_action("\r\nDo Pass / Short Debate Labor & Commerce Committee;  015-009-000")
    assert cls == ["committee-passage"]
    assert orgs == ["Labor & Commerce"]


def test_do_pass_as_amended():
    assert _categorize_action("\r\nDo Pass as Amended Executive;  013-000-000")[0] == ["committee-passage"]


def test_passed_both_houses_stays_unclassified():
    # it follows the second chamber's classified Third Reading - Passed
    assert _categorize_action("\r\nPassed Both Houses")[0] is None
