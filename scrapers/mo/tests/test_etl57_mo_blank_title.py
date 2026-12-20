"""LawSignals ETL-57: a Senate pre-file with no title yet is skipped, not fatal."""
from mo.bills import MOBillScraper

PAGE = """<div class="main-header-description">%s</div>
<div class="detail-grid__item"><label>Title</label><div>SB 610</div></div>"""


class _Resp:
    content = PAGE % "\n  "


def test_blank_title_is_skipped(monkeypatch):
    scraper = MOBillScraper.__new__(MOBillScraper)
    warnings = []
    monkeypatch.setattr(scraper, "get", lambda *a, **k: _Resp(), raising=False)
    monkeypatch.setattr(scraper, "warning", warnings.append, raising=False)
    assert list(scraper._parse_senate_billpage("u", "SB 610", None, "2027")) == []
    assert "SB 610" in warnings[0]
