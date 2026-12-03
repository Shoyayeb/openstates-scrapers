"""LawSignals ETL-43: Iowa's send to the governor."""
from ia.actions import Categorizer


def test_enrolled_and_sent_to_governor_is_executive_receipt():
    for text in (
        "Reported correctly enrolled, signed by Speaker and President, and sent to Governor.",
        "Reported correctly enrolled, signed by President and Speaker, and sent to Governor.",
    ):
        assert "executive-receipt" in Categorizer().categorize(text.lower())["classification"]
