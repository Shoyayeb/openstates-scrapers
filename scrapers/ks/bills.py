import re

from openstates.exceptions import EmptyScrape
from openstates.scrape import Scraper, Bill

from .apiv1 import SITE_ROOT, api_list, display_bill_id
from .ksapi import action_codes

ACTION_CLASSIFIERS = [
    (r"Prefiled", "filing"),
    (r"Introduced", "introduction"),
    (r"Received and Introduced", "introduction"),
    (r"Referred to.*Committee", "referral-committee"),
    (r"Rereferred to.*Committee", "referral-committee"),
    (
        r"Committee Report recommending.*passed as amended",
        "committee-passage-favorable",
    ),
    (r"Committee Report recommending.*be passed", "committee-passage-favorable"),
    (r"Committee Report recommending.*favorable", "committee-passage-favorable"),
    (
        r"Committee Report recommending.*without recommendation",
        "committee-passage-unfavorable",
    ),
    (r"Committee Report recommending.*unfavorable", "committee-passage-unfavorable"),
    (r"Committee Report.*reported out", "committee-passage"),
    (r"Committee of the Whole.*Be passed", "passage"),
    (r"Committee of the Whole.*Adopted", "passage"),
    (r"Emergency Final Action.*Passed", "passage"),
    (r"Emergency Final Action.*Failed", "failure"),
    (r"Final Action.*Passed", "passage"),
    (r"Final Action.*Failed", "failure"),
    (r"Approved by Governor", "executive-signature"),
    (r"Vetoed by Governor", "executive-veto"),
    (r"Governor.*signed", "executive-signature"),
    (r"Line Item Veto", "executive-veto-line-item"),
    (r"Veto Override.*Passed", "veto-override-passage"),
    (r"Veto Override.*Failed", "veto-override-failure"),
    (r"Died", "failure"),
]

# Associated documents the API names by key.
DOCUMENT_NAMES = {
    "fiscal_note": "Fiscal Note",
    "supp_note": "Supplemental Note",
    "supplemental_note": "Supplemental Note",
}


def _clean_sponsor_name(name):
    name = name.strip()
    for prefix in ("Sen. ", "Rep. ", "Senator ", "Representative "):
        if name.startswith(prefix):
            name = name[len(prefix) :]
            break
    for prefix in ("Senate Committee", "House Committee"):
        if name.startswith(prefix):
            name = "Committee" + name[len(prefix) :]
            break
    return name.strip()


def _classify_action(action_code, action_text):
    if action_code in action_codes and action_codes[action_code]:
        return action_codes[action_code]
    for pattern, atype in ACTION_CLASSIFIERS:
        if re.search(pattern, action_text, re.IGNORECASE):
            return atype
    return None


def _clean_action_text(text, names):
    """Tidy the API's status sentence.

    The API renders some sentences with their names cut out and the commas
    left behind ("appointed , and", "Representative C, , appointed"). The
    names are in conferee_names, so put them back where the gap is, and drop
    stray separators everywhere else.
    """
    text = re.sub(r"\s+", " ", text).strip()
    if names and re.search(r"appointed\s*,\s*and\s*$", text):
        joined = ", ".join(names[:-1]) + " and " + names[-1] if len(names) > 1 else names[0]
        text = re.sub(r"appointed\s*,\s*and\s*$", f"appointed {joined}", text)
    text = re.sub(r"(,\s*)+,", ",", text)
    text = re.sub(r",\s*(appointed)", r" \1", text)
    return text.strip(" ;,")


def _classification(bill_no):
    prefix = re.match(r"^[A-Z]+", bill_no.upper()).group()
    if prefix.endswith("CR"):
        return "concurrent resolution"
    if prefix.endswith("R"):
        return "resolution"
    return "bill"


class KSBillScraper(Scraper):
    def scrape(self, session=None):
        biennium = next(
            each["_scraped_name"]
            for each in self.jurisdiction.legislative_sessions
            if each["identifier"] == session
        )
        count = 0
        for row in api_list(self, "bill_status/", biennium=biennium):
            yield self.make_bill(session, biennium, row)
            count += 1
        self.info(f"{count} measures from the API for {biennium}")
        if not count:
            # A new biennium lists nothing until its first prefiling. The
            # API answered (a challenge raises in api_get), so this is real.
            raise EmptyScrape

    def make_bill(self, session, biennium, row):
        bill_no = row["BILLNO"]
        bill_id = display_bill_id(row.get("NAME") or bill_no)
        title = (row.get("SHORTTITLE") or row.get("LONGTITLE") or bill_id).strip()
        chamber = "upper" if bill_no.upper().startswith("S") else "lower"

        bill = Bill(
            bill_id,
            session,
            title,
            chamber=chamber,
            classification=_classification(bill_no),
        )
        long_title = (row.get("LONGTITLE") or "").strip()
        if long_title and long_title != title:
            bill.add_abstract(long_title, note="long title")
        bill.add_source(f"{SITE_ROOT}/{biennium}/bills/{bill_no}/")
        bill.add_source(
            f"{SITE_ROOT}/api/v1/bill_status/{bill_no}/?biennium={biennium}",
            note="api",
        )

        primary = []
        for name in row.get("ORIGINAL_SPONSOR") or []:
            clean = _clean_sponsor_name(name)
            if clean and clean not in primary:
                primary.append(clean)
        for name in primary:
            bill.add_sponsorship(
                name=name,
                entity_type="organization" if "committee" in name.lower() else "person",
                primary=True,
                classification="primary",
            )
        for name in row.get("SPONSOR_NAMES") or []:
            clean = _clean_sponsor_name(name)
            if not clean or clean in primary:
                continue
            bill.add_sponsorship(
                name=clean,
                entity_type="organization" if "committee" in clean.lower() else "person",
                primary=False,
                classification="cosponsor",
            )

        for version in row.get("versions") or []:
            label = (version.get("VERSION") or "").strip() or "Version"
            document = version.get("document")
            if document:
                bill.add_version_link(
                    label,
                    f"{SITE_ROOT}/{biennium}{document}",
                    media_type="application/pdf",
                    on_duplicate="ignore",
                )
            for key, path in (version.get("associated_documents") or {}).items():
                if not path:
                    continue
                name = DOCUMENT_NAMES.get(key, key.replace("_", " ").title())
                bill.add_document_link(
                    f"{label} {name}",
                    f"{SITE_ROOT}/{biennium}{path}",
                    media_type="application/pdf",
                    on_duplicate="ignore",
                )

        history = sorted(
            row.get("HISTORY") or [],
            key=lambda h: (h.get("session_date") or "", h.get("occurred_datetime") or ""),
        )
        for item in history:
            code = item.get("action_code") or ""
            # Hearing notices are events (events.py reads /hearings/), and the
            # bill pages never listed them as actions.
            if code.startswith("misc_he"):
                continue
            date = item.get("session_date") or (item.get("occurred_datetime") or "")[:10]
            text = _clean_action_text(item.get("status") or "", item.get("conferee_names"))
            if not date or not text:
                self.warning(f"{bill_id}: action without date or text: {item}")
                continue
            actor = "upper" if (item.get("chamber") or "").lower() == "senate" else "lower"
            bill.add_action(
                text,
                date,
                chamber=actor,
                classification=_classify_action(code, text),
            )

        return bill
