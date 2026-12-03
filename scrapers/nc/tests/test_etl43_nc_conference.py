"""LawSignals ETL-43: NC conference reports and laws without signature."""
from nc.bills import NCBillScraper


def classify(action):
    for pattern, atype in NCBillScraper._action_classifiers.items():
        if action.startswith(pattern):
            return atype
    return None


def test_conference_report_adopted_is_passage():
    assert classify("Conf Report Adopted") == "passage"
    assert classify("Conf Report Adopted 3rd") == "passage"


def test_became_law_without_signature_spelled_out():
    assert classify("Became Law Without Signature") == "became-law"


def test_the_report_being_filed_is_not_a_vote():
    assert classify("Conf Com Reported") is None
