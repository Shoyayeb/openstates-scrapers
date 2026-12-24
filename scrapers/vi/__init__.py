# from utils import url_xpath
from openstates.scrape import State

from .bills import VIBillScraper
from .events import VIEventScraper
import requests


class VirginIslands(State):
    scrapers = {
        "bills": VIBillScraper,
        "events": VIEventScraper,
    }
    legislative_sessions = [
        {
            "_scraped_name": "30",
            "classification": "primary",
            "identifier": "30",
            "name": "2013-2014 Regular Session",
            "start_date": "2013-01-09",
            "end_date": "2014-12-31",
        },
        {
            "_scraped_name": "31",
            "classification": "primary",
            "identifier": "31",
            "name": "2015-2016 Regular Session",
            "start_date": "2015-01-09",
            "end_date": "2016-12-31",
        },
        {
            "_scraped_name": "32",
            "classification": "primary",
            "identifier": "32",
            "name": "2017-2018 Regular Session",
            "start_date": "2017-01-09",
            "end_date": "2018-12-31",
        },
        {
            "_scraped_name": "33",
            "classification": "primary",
            "identifier": "33",
            "name": "2019-2020 Regular Session",
            "start_date": "2019-01-09",
            "end_date": "2020-12-31",
        },
        {
            "_scraped_name": "34",
            "classification": "primary",
            "identifier": "34",
            "name": "2021-2022 Regular Session",
            "start_date": "2021-01-09",
            "end_date": "2022-12-31",
        },
        {
            "_scraped_name": "35",
            "classification": "primary",
            "identifier": "35",
            "name": "2023-2024 Regular Session",
            "start_date": "2023-01-09",
            "end_date": "2024-12-31",
            "active": False,
        },
        {
            "_scraped_name": "36",
            "classification": "primary",
            "identifier": "36",
            "name": "2025-2026 Regular Session",
            "start_date": "2025-01-09",
            "end_date": "2026-12-31",
            "active": True,
        },
        {
            # LawSignals OPS-100, read 24 Dec 2026: 48 U.S.C. 1573, the second Monday in
            # January.
            "_scraped_name": "37",
            "classification": "primary",
            "identifier": "37",
            "name": "2027-2028 Regular Session",
            "start_date": "2027-01-11",
            "end_date": "2028-12-31",
            "active": True,
        },
    ]
    ignored_scraped_sessions = ["21", "22", "23", "24", "25", "26", "27", "28", "29"]

    def get_session_list(self):
        sessions = []
        # As of 2026 the site moved from JSON API on :8082 to HTML on :443
        resp = requests.get(
            "https://billtracking.legvi.org/", verify=False
        )
        # The homepage shows the current legislature number in the header
        # and we can parse it from the page. For now return known sessions.
        import re

        match = re.search(r"(\d+)(?:th|st|nd|rd)\s+Legislature", resp.text)
        if match:
            current = int(match.group(1))
            sessions = [str(i) for i in range(30, current + 1)]
        else:
            # Fallback to known sessions
            sessions = [str(i) for i in range(30, 37)]
        return sessions
