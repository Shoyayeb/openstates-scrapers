"""LawSignals ETL-57: the MA target list keeps its order and the run stops in time."""
from ma import bills
from ma.bills import MABillScraper, filter_bill_list, read_bill_list_file


def meta(bill, docket=None):
    return {"BillNumber": bill, "DocketNumber": docket}


def test_list_file_order_is_kept(tmp_path):
    path = tmp_path / "t.txt"
    path.write_text("S 9\nH1\nhd5\nS9\n")
    wanted = read_bill_list_file(str(path))
    assert wanted == ["S9", "H1", "HD5"]
    found = filter_bill_list(
        [meta("H1"), meta(None, "HD5"), meta("H2", "HD2"), meta("S9", "SD1")], wanted
    )
    assert [m["BillNumber"] or m["DocketNumber"] for m in found] == ["S9", "H1", "HD5"]


def test_a_line_names_its_own_court(tmp_path):
    # OPS-100: every General Court numbers from H1, so H1 alone is ambiguous
    path = tmp_path / "t.txt"
    path.write_text("195/HD77\n194/H 1\nS9\n")
    assert read_bill_list_file(str(path), "194") == ["H1", "S9"]
    assert read_bill_list_file(str(path), "195") == ["HD77", "S9"]


def test_a_second_session_does_not_read_the_first_ones_bills(monkeypatch, tmp_path):
    path = tmp_path / "t.txt"
    path.write_text("194/H1\n195/H1\n195/HD2\n")
    lists = {"194": [meta("H1"), meta("H2")], "195": [meta(None, "HD2")]}
    read = []

    class Response:
        def __init__(self, url):
            court = url.split("/GeneralCourts/")[1].split("/")[0]
            self.content = bills.json.dumps(lists[court])

    for session in ("194th", "195th"):
        scraper = MABillScraper.__new__(MABillScraper)
        monkeypatch.setattr(scraper, "info", lambda *a: None, raising=False)
        monkeypatch.setattr(scraper, "get", lambda url, **kw: Response(url), raising=False)
        monkeypatch.setattr(
            scraper, "scrape_bill",
            lambda s, m, c: read.append((s, m["BillNumber"] or m["DocketNumber"])) or iter(()),
            raising=False,
        )
        list(scraper.scrape(session=session, bill_list_file=str(path)))
    assert read == [("194th", "H1"), ("195th", "HD2")]


def run(monkeypatch, tmp_path, clock):
    path = tmp_path / "t.txt"
    path.write_text("S9\nH1\nH2\n")
    scraper = MABillScraper.__new__(MABillScraper)
    read = []
    warnings = []
    monkeypatch.setattr(scraper, "info", lambda *a: None, raising=False)
    monkeypatch.setattr(scraper, "warning", warnings.append, raising=False)

    def bill_list(session):
        scraper.bill_list = [meta("H1"), meta("H2"), meta("S9")]

    def scrape_bill(session, bill_meta, chamber):
        read.append((bill_meta["BillNumber"], chamber))
        yield bill_meta

    monkeypatch.setattr(scraper, "scrape_bill_list", bill_list, raising=False)
    monkeypatch.setattr(scraper, "scrape_bill", scrape_bill, raising=False)
    ticks = iter(clock)
    monkeypatch.setattr(bills.time, "monotonic", lambda: next(ticks))
    monkeypatch.setattr(bills, "_run_started", None)
    list(scraper.scrape(session="194th", bill_list_file=str(path)))
    return read, warnings


def test_all_listed_bills_are_read_in_order(monkeypatch, tmp_path):
    read, warnings = run(monkeypatch, tmp_path, [0, 1, 2, 3])
    assert read == [("S9", "upper"), ("H1", "lower"), ("H2", "lower")]
    assert warnings == []


def test_the_run_stops_when_the_budget_is_spent(monkeypatch, tmp_path):
    over = bills.TIME_BUDGET_MINUTES * 60 + 1
    read, warnings = run(monkeypatch, tmp_path, [0, 1, over])
    assert read == [("S9", "upper")]
    assert "2 of 3 bills left" in warnings[0]
