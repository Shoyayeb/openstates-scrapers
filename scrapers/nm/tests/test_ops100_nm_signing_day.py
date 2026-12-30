"""OPS-100: New Mexico's signing day is DateSigned, not the day it was typed in."""

import pytest

from nm.bills import action_day


def row(code, entered, signed=""):
    return {"ActionCode": code, "EntryDate": entered, "DateSigned": signed}


@pytest.mark.parametrize(
    "action, day",
    [
        # HB 80 of 2026: "Signed by Governor - Chapter 60 - Mar. 9"
        (row("7804", "03/10/26 08:44:41", "Mar. 9"), "2026-03-09"),
        # SB 163 of 2025: thirteen days late
        (row("7804", "04/01/25 09:10:00", "Mar. 19"), "2025-03-19"),
        # SB 104 of 2026, law without signature
        (row("7808", "02/24/26 15:10:25", "Feb. 19"), "2026-02-19"),
        # entered the same day
        (row("7804", "03/06/26 11:00:00", "Mar. 6"), "2026-03-06"),
        # over the new year
        (row("7804", "01/02/27 09:00:00", "Dec. 30"), "2026-12-30"),
        # memorials and vetoes carry no day of their own
        (row("7805", "02/26/26 12:53:20"), "2026-02-26"),
        (row("7806", "03/11/26 08:44:41"), "2026-03-11"),
        # a floor action keeps the day it was entered, whatever DateSigned says
        (row("7661", "03/20/25 10:00:00", "Mar. 1"), "2025-03-20"),
    ],
)
def test_action_day(action, day):
    assert action_day(action).strftime("%Y-%m-%d") == day


@pytest.mark.parametrize("signed", ["Mar. 12", "Jan. 3", "Mar. 39", "soon", "Foo. 9"])
def test_a_slip_keeps_the_entry_day(signed):
    action = row("7804", "03/10/26 08:44:41", signed)
    assert action_day(action).strftime("%Y-%m-%d") == "2026-03-10"
