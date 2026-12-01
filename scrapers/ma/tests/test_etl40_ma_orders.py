"""LawSignals ETL-40: MA committee reports to the Orders of the Day."""
from ma.actions import Categorizer


def test_orders_of_the_day_is_committee_passage():
    for text in (
        "Committee reported that the matter be placed in the Orders of the Day for the next sitting",
        "Committee reported that the matter be placed in the Orders of the Day for the next session",
        "Committee reported that the matter be placed in the Ordersof the Day for the next sitting",
    ):
        assert "committee-passage" in Categorizer().categorize(text)["classification"]


def test_ought_to_be_adopted_is_a_favorable_report():
    cls = Categorizer().categorize("Committee reported ought to be adopted")["classification"]
    assert "committee-passage-favorable" in cls
