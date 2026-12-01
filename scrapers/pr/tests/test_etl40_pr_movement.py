"""LawSignals ETL-40: PR committee reports and chamber passage."""
import datetime

import pytz
from openstates.scrape import Bill

from pr.bills import PRBillScraper, mark_committee_reports

TZ = pytz.timezone("America/Puerto_Rico")


def _day(d):
    return TZ.localize(datetime.datetime(2026, 11, d))


def _bill(bill_id, *actions):
    scraper = PRBillScraper.__new__(PRBillScraper)
    bill = Bill(bill_id, legislative_session="2025-2028", title="t")
    for desc, date in actions:
        actor, atype = scraper.classify_action(desc)
        bill.add_action(desc, date, chamber=actor or None, classification=atype)
    return bill


REPORTS = [
    "1er Informe Comisión rendido con enmiendas",
    "1er Informe Comisión rendido sin enmiendas",
    "1er Informe Conjunto Comisiones rendido con enmiendas",
    "2do Informe Comisión rendido sin enmiendas",
    "3er Informe Comisión rendido con enmiendas",
]


def test_committee_reports_on_a_bill_are_committee_passage():
    bill = _bill("PS1226", *[(r, _day(13)) for r in REPORTS])
    assert mark_committee_reports(bill.identifier, bill.actions) == len(REPORTS)
    for act in bill.actions:
        assert "committee-passage" in act["classification"], act["description"]
    # the existing amendment-amendment is kept beside it
    assert "amendment-amendment" in bill.actions[0]["classification"]


def test_partial_final_and_conference_reports_are_not():
    bill = _bill(
        "PC0100",
        ("1er Informe Parcial rendido", _day(3)),
        ("Informe Final rendido Comisión(es)", _day(4)),
        ("1er Informe de Comité de Conferencia rendido", _day(5)),
        ("1er Informe Comisión proponiendo la confirmación", _day(6)),
    )
    assert mark_committee_reports(bill.identifier, bill.actions) == 0


def test_simple_resolutions_are_skipped_but_joint_ones_are_not():
    report = ("1er Informe Comisión rendido con enmiendas", _day(13))
    assert mark_committee_reports("RS0412", _bill("RS0412", report).actions) == 0
    assert mark_committee_reports("RC0300", _bill("RC0300", report).actions) == 0
    assert mark_committee_reports("RCS0101", _bill("RCS0101", report).actions) == 1
    assert mark_committee_reports("RKS0020", _bill("RKS0020", report).actions) == 1


def test_a_same_day_no_recomienda_is_not_a_passage():
    bill = _bill(
        "PS0900",
        ("1er Informe Comisión rendido sin enmiendas", _day(13)),
        ("Comisión no recomienda aprobación de la medida", _day(13)),
        ("2do Informe Comisión rendido con enmiendas", _day(20)),
    )
    assert mark_committee_reports(bill.identifier, bill.actions) == 1
    assert "committee-passage" not in bill.actions[0]["classification"]
    assert "committee-passage" in bill.actions[2]["classification"]


def test_aprobada_por_camara_or_senado_is_passage():
    scraper = PRBillScraper.__new__(PRBillScraper)
    assert scraper.classify_action("Aprobada por Cámara por unanimidad") == ["lower", "passage"]
    assert scraper.classify_action("Aprobado por el Senado conforme a la Regla 33") == [
        "upper",
        "passage",
    ]
    assert scraper.classify_action("Aprobado por Cámara en Votación Final") == ["lower", "passage"]
    assert scraper.classify_action("Aprobado con enmiendas en sala")[1] == "amendment-passage"
    assert scraper.classify_action("Aprobado sin enmiendas")[1] is None
