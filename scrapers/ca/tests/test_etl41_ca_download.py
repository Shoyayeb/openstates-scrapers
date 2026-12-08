"""LawSignals ETL-41 and ETL-45: load the newest CA dump that holds bill rows."""
import zipfile
from datetime import datetime

import pytest

from ca.download import bill_rows_bytes, candidates, fetch_usable, parse_size

# The listing on 2026-12-08, the day after the 2027-2028 session convened:
# the dailies are the new session's whole database, 1.3 MB to 2.0 MB.
CONTENTS = {
    "pubinfo_2023.zip": datetime(2024, 11, 24, 21, 26),
    "pubinfo_2025.zip": datetime(2026, 11, 29, 21, 26),
    "pubinfo_2027.zip": datetime(2026, 12, 6, 21, 22),
    "pubinfo_Mon.zip": datetime(2026, 12, 7, 21, 20),
    "pubinfo_daily_Fri.zip": datetime(2026, 12, 4, 21, 20),
    "pubinfo_daily_Mon.zip": datetime(2026, 12, 7, 21, 20),
    "pubinfo_daily_Tue.zip": datetime(2026, 12, 8, 4, 20),
    "pubinfo_load.zip": datetime(2021, 5, 26, 12, 35),
}


def test_parse_size():
    assert parse_size("1.1G") == int(1.1 * 1024**3)
    assert parse_size("450K") == 450 * 1024
    assert parse_size("302") == 302
    assert parse_size("") is None


def test_candidates_are_dailies_newest_first_then_the_newest_session_file():
    assert candidates(CONTENTS) == [
        "pubinfo_daily_Tue.zip",
        "pubinfo_daily_Mon.zip",
        "pubinfo_daily_Fri.zip",
        "pubinfo_2027.zip",
    ]


def _fetch_usable(bills):
    fetched = []
    chosen = fetch_usable(
        CONTENTS, fetch=fetched.append, bill_bytes=lambda f: bills.get(f, 0)
    )
    return chosen, fetched


def test_a_small_daily_with_bills_is_loaded():
    # ETL-45: 2.0 MB and 102 bills. The 100 MB floor of ETL-41 skipped it.
    chosen, fetched = _fetch_usable({"pubinfo_daily_Tue.zip": 17015})
    assert chosen == "pubinfo_daily_Tue.zip"
    assert fetched == ["pubinfo_daily_Tue.zip"]


def test_a_daily_without_bill_rows_is_skipped():
    # ETL-41: the 1.3 MB dailies before the session convened held no BILL_TBL.
    chosen, fetched = _fetch_usable({"pubinfo_daily_Fri.zip": 900})
    assert chosen == "pubinfo_daily_Fri.zip"
    assert fetched == ["pubinfo_daily_Tue.zip", "pubinfo_daily_Mon.zip", "pubinfo_daily_Fri.zip"]


def test_no_daily_with_bills_falls_back_to_the_session_file():
    chosen, _ = _fetch_usable({"pubinfo_2027.zip": 5})
    assert chosen == "pubinfo_2027.zip"


def test_nothing_usable_raises_before_anything_is_dropped():
    with pytest.raises(RuntimeError):
        _fetch_usable({})


def test_bill_rows_bytes_reads_the_archive(tmp_path):
    with_bills = tmp_path / "with.zip"
    with zipfile.ZipFile(with_bills, "w") as z:
        z.writestr("BILL_TBL.dat", "`202720280AB1`\t`20272028`\n")
        z.writestr("BILL_HISTORY_TBL.dat", "x")
    without = tmp_path / "without.zip"
    with zipfile.ZipFile(without, "w") as z:
        z.writestr("LAW_SECTION_TBL.dat", "x")
    empty = tmp_path / "empty.zip"
    with zipfile.ZipFile(empty, "w") as z:
        z.writestr("BILL_TBL.dat", "")
    assert bill_rows_bytes(str(with_bills)) > 0
    assert bill_rows_bytes(str(without)) == 0
    assert bill_rows_bytes(str(empty)) == 0
