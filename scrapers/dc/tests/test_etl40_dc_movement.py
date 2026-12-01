"""LawSignals ETL-40: DC committee reports and the Council's passing vote."""
import datetime
import os

import pytz

os.environ.setdefault("DC_API_KEY", "test")

from openstates.scrape import Bill  # noqa: E402
from dc.actions import Bill_Categorizer  # noqa: E402
from dc.bills import mark_reported_markups  # noqa: E402

TZ = pytz.timezone("US/Eastern")


def _day(y, m, d):
    return TZ.localize(datetime.datetime(y, m, d))


def _bill(*actions):
    bill = Bill("B26-0259", legislative_session="26", title="t")
    for desc, date in actions:
        bill.add_action(desc, date, chamber="legislature", classification=[])
    return bill


def test_a_printed_markup_is_a_committee_passage_and_a_postponed_one_is_not():
    # B26-0026 was reported on 13 Nov (a committee print); B26-0259's markup
    # on 17 Nov was postponed (no print), and LIMS history reads the same.
    bill = _bill(
        ("Committee Mark-up of B26-0259 by the Youth Affairs Committee", _day(2026, 11, 13)),
        ("Committee Mark-up of B26-0259 by the Youth Affairs Committee", _day(2026, 11, 17)),
        ("Referred to Committee on Youth Affairs", _day(2026, 11, 13)),
    )
    markups = [
        {"committeeActionDate": "2026-11-13T00:00:00",
         "committeePrint": "https://lims.dccouncil.gov/downloads/x/Committee_Print1.pdf"},
        {"committeeActionDate": "2026-11-17T00:00:00", "committeePrint": None},
    ]
    assert mark_reported_markups(bill.actions, markups) == 1
    printed, postponed, referral = bill.actions
    assert printed["classification"] == ["committee-passage"]
    assert postponed["classification"] == []
    # only markup actions are touched, even on the printed date
    assert referral["classification"] == []


def test_marking_is_idempotent_and_tolerates_no_markups():
    bill = _bill(("Committee Mark-up of B26-0026 by the X Committee", _day(2026, 11, 13)))
    markups = [{"committeeActionDate": "2026-11-13T00:00:00", "committeePrint": "p.pdf"}]
    mark_reported_markups(bill.actions, markups)
    assert mark_reported_markups(bill.actions, markups) == 0
    assert bill.actions[0]["classification"] == ["committee-passage"]
    assert mark_reported_markups(bill.actions, None) == 0


def test_final_reading_is_passage_and_keeps_reading_3():
    cat = Bill_Categorizer()
    for text in ("Final Reading", "Final Reading, CC"):
        assert sorted(cat.categorize(text)["classification"]) == ["passage", "reading-3"]
    assert "passage" not in cat.categorize("First Reading")["classification"]
    assert "passage" not in cat.categorize("Final Reading, Failed")["classification"]
