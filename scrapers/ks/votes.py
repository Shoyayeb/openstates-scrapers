import dateutil.parser
import pytz

from openstates.exceptions import EmptyScrape
from openstates.scrape import Scraper, VoteEvent

from .apiv1 import API_ROOT, api_get, api_list, display_bill_id

TZ = pytz.timezone("America/Chicago")

OPTIONS = {
    "yea": "yes",
    "nay": "no",
    "absent": "absent",
    "present": "other",
    "not_voting": "not voting",
}


class KSVoteScraper(Scraper):
    def scrape(self, session=None):
        biennium = next(
            each["_scraped_name"]
            for each in self.jurisdiction.legislative_sessions
            if each["identifier"] == session
        )
        count = 0
        for row in api_list(self, "votes/", biennium=biennium):
            vote = self.make_vote(session, row)
            if vote:
                count += 1
                yield vote
        if not count:
            raise EmptyScrape

    def make_vote(self, session, row):
        if not row.get("bill_no") or not row.get("apn"):
            return None
        # The list carries the tally; the members are on the detail record.
        detail_url = f"{API_ROOT}votes/{row['apn']}/"
        detail = api_get(self, detail_url)
        members = detail.get("members") or {}
        tally = detail.get("tally") or row.get("tally") or {}

        occurred = detail.get("occurred") or row.get("occurred")
        when = dateutil.parser.parse(occurred)
        if when.tzinfo is None:
            when = TZ.localize(when)
        date = when.astimezone(TZ).date()

        journal = detail.get("journal_element") or {}
        motion = (
            (detail.get("motion") or "").strip()
            or (journal.get("action_label") or "").strip().rstrip(";")
            or "Roll call"
        )
        chamber = "upper" if (detail.get("chamber") or "").lower() == "senate" else "lower"
        yes = int(tally.get("yea") or 0)
        no = int(tally.get("nay") or 0)

        vote = VoteEvent(
            bill=display_bill_id(row["bill_no"]),
            start_date=date.strftime("%Y-%m-%d"),
            chamber=chamber,
            motion_text=motion,
            legislative_session=session,
            result="pass" if yes > no else "fail",
            classification="passage",
        )
        vote.dedupe_key = row["apn"]
        vote.set_count("yes", yes)
        vote.set_count("no", no)
        vote.set_count("absent", int(tally.get("absent") or 0))
        vote.set_count("not voting", int(tally.get("not_voting") or 0))
        vote.set_count("other", int(tally.get("present") or 0))
        vote.add_source(detail_url)

        for key, option in OPTIONS.items():
            for member in members.get(key) or []:
                name = (member.get("name") or "").strip()
                if name:
                    vote.vote(option, name)
        return vote
