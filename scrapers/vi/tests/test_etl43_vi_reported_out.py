"""LawSignals ETL-43: VI committee reports to the floor."""
from vi.bills import _NOT_REPORTED, _REPORTED_OUT


def reported(description):
    return bool(_REPORTED_OUT.search(description)) and not _NOT_REPORTED.search(description)


def test_reported_out_to_the_floor():
    assert reported("REPORTED OUT TO THE FLOOR")
    assert reported("AMENDED AND REPORTED OUT TO THE FLOOR; AMEND NO. 36-870")
    assert reported("AMENDED ABD REPORTED OUT TO THE FLOOR")


def test_held_or_not_reported():
    assert not reported("HELD IN COMMITTEE")
    assert not reported("NOT REPORTED OUT")
