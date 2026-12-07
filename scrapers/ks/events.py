import datetime
from collections import defaultdict

import dateutil.parser
import pytz

from openstates.exceptions import EmptyScrape
from openstates.scrape import Scraper, Event

from .apiv1 import SITE_ROOT, api_list, display_bill_id


class KSEventScraper(Scraper):
    tz = pytz.timezone("America/Chicago")
    date_range = 30

    def scrape(self, session, start=None):
        # By default only scrape recent and future hearings, as the HTML
        # scraper did: from 30 days ago.
        if start is None:
            start_date = datetime.date.today() - datetime.timedelta(days=self.date_range)
        else:
            start_date = dateutil.parser.parse(start).date()

        biennium = next(
            each["_scraped_name"]
            for each in self.jurisdiction.legislative_sessions
            if each["identifier"] == session
        )

        grouped = defaultdict(list)
        for row in api_list(
            self, "hearings/", biennium=biennium, **{"from": start_date.isoformat()}
        ):
            if not row.get("hearing_date"):
                continue
            # hearing_datetime carries a Z but is Central wall-clock time
            # (11:30 AM is "11:30:00Z"), so build the time from its parts.
            when = dateutil.parser.parse(
                f"{row['hearing_date']} {row.get('hearing_time') or '00:00'}"
            )
            when = self.tz.localize(when)
            chamber = (row.get("chamber") or "").strip()
            committee = (row.get("committee_title") or "").strip()
            room = (row.get("room") or "").strip()
            grouped[(when, chamber, committee, room)].append(row)

        count = 0
        for (when, chamber, committee, room), rows in grouped.items():
            name = f"{chamber} {committee}".strip()
            event = Event(
                start_date=when,
                name=name,
                location_name=room or "Not listed",
            )
            event.dedupe_key = f"{chamber}#{committee}#{room}#{when}"[:499]
            event.add_participant(name, type="committee", note="host")
            event.add_source(
                f"{SITE_ROOT}/api/v1/hearings/?biennium={biennium}"
                f"&from={when.date().isoformat()}&to={when.date().isoformat()}"
            )
            if rows[0].get("status") == "cancelled":
                event.status = "cancelled"
            seen = set()
            for row in rows:
                for bill_no in row.get("bill_numbers") or []:
                    bill_id = display_bill_id(bill_no)
                    if bill_id in seen:
                        continue
                    seen.add(bill_id)
                    agenda = event.add_agenda_item(bill_id)
                    agenda.add_bill(bill_id)
            count += 1
            yield event

        if not count:
            raise EmptyScrape
