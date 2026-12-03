"""LawSignals ETL-43: an MP Final Reading is the passage vote."""
import inspect

from openstates.scrape import Bill

from mp.bills import MPBillScraper


def test_final_reading_is_passed_with_passage():
    src = inspect.getsource(MPBillScraper)
    assert '"House Final Reading", "lower", ["reading-2", "passage"]' in src
    assert '"Senate Final Reading", "upper", ["reading-2", "passage"]' in src


def test_do_action_takes_a_list():
    s = MPBillScraper.__new__(MPBillScraper)
    s.get_cell_text = lambda page, text: "10/02/2026"
    bill = Bill("HB 24-108", legislative_session="24", chamber="lower", title="t")
    s.do_action(bill, None, "House Final Reading", "lower", ["reading-2", "passage"])
    assert set(bill.actions[0]["classification"]) == {"reading-2", "passage"}
