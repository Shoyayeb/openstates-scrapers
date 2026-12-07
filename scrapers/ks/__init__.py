import requests
from openstates.scrape import State
from .bills import KSBillScraper
from .events import KSEventScraper
from .votes import KSVoteScraper
from .apiv1 import API_ROOT


# Kansas API's 429 error response includes:
# You have received this notification because this IP address is querying
# the kslegislature.org website at a high rate. If the queries are generated
# by an automated tool, please introduce a delay rate of 3-5 seconds between queries.
settings = dict(SCRAPELIB_TIMEOUT=300, SCRAPELIB_RPM=12)


class Kansas(State):
    scrapers = {
        "bills": KSBillScraper,
        "events": KSEventScraper,
        "votes": KSVoteScraper,
    }
    legislative_sessions = [
        {
            "_scraped_name": "b2011_12",
            "classification": "primary",
            "identifier": "2011-2012",
            "name": "2011-2012 Regular Session",
            "start_date": "2011-01-12",
            "end_date": "2012-05-14",
        },
        {
            "_scraped_name": "b2013_14",
            "classification": "primary",
            "identifier": "2013-2014",
            "name": "2013-2014 Regular Session",
            "start_date": "2013-01-14",
            "end_date": "2014-05-30",
        },
        {
            "_scraped_name": "b2015_16",
            "classification": "primary",
            "identifier": "2015-2016",
            "name": "2015-2016 Regular Session",
            "start_date": "2013-01-14",
            "end_date": "2016-06-01",
        },
        {
            "_scraped_name": "b2017_18",
            "classification": "primary",
            "identifier": "2017-2018",
            "name": "2017-2018 Regular Session",
            "start_date": "2017-01-09",
            "end_date": "2018-04-07",
        },
        {
            "_scraped_name": "b2019_20",
            "classification": "primary",
            "identifier": "2019-2020",
            "name": "2019-2020 Regular Session",
            "start_date": "2019-01-14",
            "end_date": "2020-05-21",
        },
        {
            "_scraped_name": "b2020s",
            "classification": "special",
            "identifier": "2020S1",
            "name": "2020 Special Session",
            "start_date": "2019-06-03",
            "end_date": "2020-06-04",
        },
        {
            "_scraped_name": "b2021_22",
            "classification": "primary",
            "identifier": "2021-2022",
            "name": "2021-2022 Regular Session",
            "start_date": "2021-01-11",
            "end_date": "2022-05-23",
            "active": False,
        },
        {
            "_scraped_name": "b2021s",
            "classification": "special",
            "identifier": "2021S1",
            "name": "2021 Special Session",
            "start_date": "2021-11-22",
            "end_date": "2021-11-21",
            "active": False,
        },
        {
            "_scraped_name": "b2023_24",
            "classification": "primary",
            "identifier": "2023-2024",
            "name": "2023-2024 Regular Session",
            "start_date": "2023-01-09",
            "end_date": "2024-05-21",
            "active": False,
        },
        {
            "_scraped_name": "b2025_26",
            "classification": "primary",
            "identifier": "2025-2026",
            "name": "2025-2026 Regular Session",
            "start_date": "2025-01-13",
            "end_date": "2026-04-10",
            # Adjourned sine die. Inactive so the API scraper (LawSignals
            # ETL-46) never re-imports it: the API words actions differently
            # from the old bill pages, which would rewrite stored history.
            "active": False,
        },
        {
            "_scraped_name": "b2027_28",
            "classification": "primary",
            "identifier": "2027-2028",
            "name": "2027-2028 Regular Session",
            "start_date": "2027-01-11",
            "end_date": "2028-05-31",
            "active": True,
        },
    ]
    ignored_scraped_sessions = []

    def get_session_list(self):
        # LawSignals ETL-46: every HTML page on kslegislature.gov answers a
        # Cloudflare browser challenge since about 1 December 2026, so the
        # session list comes from the public API instead. An error raises:
        # the old fallback to the active sessions hid a dead site.
        response = requests.get(
            API_ROOT + "biennia/",
            headers={"Accept": "application/json"},
            timeout=60,
        )
        response.raise_for_status()
        data = response.json()
        slugs = [data["active"]["biennium"]]
        slugs += [each["biennium"] for each in data.get("archived") or []]
        return slugs
