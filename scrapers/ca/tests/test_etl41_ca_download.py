"""LawSignals ETL-41: never load a partial CA daily dump."""
from datetime import datetime

import pytest

from ca.download import choose_file, parse_size

# The listing on 2026-12-02: Tuesday's daily was published at 04:20 and 1.3M.
CONTENTS = {
    "pubinfo_2025.zip": datetime(2026, 11, 29, 21, 26),
    "pubinfo_daily_Sun.zip": datetime(2026, 11, 29, 21, 29),
    "pubinfo_Mon.zip": datetime(2026, 11, 30, 21, 20),
    "pubinfo_daily_Mon.zip": datetime(2026, 11, 30, 21, 23),
    "pubinfo_daily_Tue.zip": datetime(2026, 12, 1, 4, 20),
    "pubinfo_load.zip": datetime(2021, 5, 26, 12, 35),
}
SIZES = {
    "pubinfo_2025.zip": parse_size("1.2G"),
    "pubinfo_daily_Sun.zip": parse_size("1.1G"),
    "pubinfo_Mon.zip": parse_size("450K"),
    "pubinfo_daily_Mon.zip": parse_size("1.1G"),
    "pubinfo_daily_Tue.zip": parse_size("1.3M"),
    "pubinfo_load.zip": parse_size("15K"),
}


def test_parse_size():
    assert parse_size("1.1G") == int(1.1 * 1024**3)
    assert parse_size("450K") == 450 * 1024
    assert parse_size("302") == 302
    assert parse_size("") is None


def test_a_partial_daily_dump_is_skipped():
    assert choose_file(CONTENTS, SIZES) == "pubinfo_daily_Mon.zip"


def test_without_sizes_the_newest_daily_still_wins():
    # Old behaviour kept when the listing has no size column.
    assert choose_file(CONTENTS) == "pubinfo_daily_Tue.zip"


def test_no_whole_daily_falls_back_to_the_session_file():
    sizes = dict(SIZES, **{"pubinfo_daily_Sun.zip": 10, "pubinfo_daily_Mon.zip": 10})
    assert choose_file(CONTENTS, sizes) == "pubinfo_2025.zip"


def test_nothing_usable_raises_before_anything_is_dropped():
    with pytest.raises(RuntimeError):
        choose_file({"pubinfo_daily_Tue.zip": datetime(2026, 12, 1)}, {"pubinfo_daily_Tue.zip": 10})
