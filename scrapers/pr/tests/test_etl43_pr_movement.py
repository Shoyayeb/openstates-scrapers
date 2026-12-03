"""LawSignals ETL-43: PR enactment, governor, conference and defeat wording."""
from pr.bills import PRBillScraper, mark_committee_reports

classify = PRBillScraper.classify_action.__get__(PRBillScraper.__new__(PRBillScraper))


def test_law_and_joint_resolution_numbers_are_enactment():
    assert classify("Ley 214-2026") == ["executive", "executive-signature"]
    assert classify("Res. Conj.  12-2026") == ["executive", "executive-signature"]


def test_sent_to_the_governor_in_either_gender():
    assert classify("Enviado a la Gobernadora") == ["executive", "executive-receipt"]
    assert classify("Enviado al Gobernador") == ["executive", "executive-receipt"]


def test_conference_version_passing_each_chamber():
    assert classify("Cámara aprueba informe de Comisión de Conferencia") == ["lower", "passage"]
    assert classify("Senado aprueba informe de Comisión de Conferencia") == ["upper", "passage"]


def test_defeats_are_failures():
    assert classify("Derrotada por el Senado en Votación Final") == ["upper", "failure"]
    assert classify("Derrotada por Cámara en Votación Final") == ["lower", "failure"]
    assert classify("Derrotado a viva voz") == ["", "failure"]


def test_the_amendment_step_is_still_not_passage():
    # PC 111: amendments approved, then defeated on the final vote
    assert classify("Aprobado con enmiendas en sala") == ["", "amendment-passage"]
    assert classify("Aprobado con enmiendas del informe") == ["", "amendment-passage"]


def test_a_committee_report_without_an_ordinal_suffix():
    acts = [{"description": "1 Informe Comisión rendido con enmiendas", "date": "2026-11-10", "classification": []}]
    assert mark_committee_reports("PC 1334", acts) == 1
    assert acts[0]["classification"] == ["committee-passage"]
