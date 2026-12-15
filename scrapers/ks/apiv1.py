"""Client helpers for the Kansas Legislature's public API, /api/v1/.

Since about 1 December 2026 every HTML page on kslegislature.gov, and the old
KLISS API at /li/api/v13/rev-1/, answers 403 with a Cloudflare browser
challenge ("cf-mitigated: challenge") to any non-browser client, including
Open States' own runs. The Legislative Research Department's read-only API at
/api/v1/ (OpenAPI schema at /api/schema/) is not challenged and carries bill
status, history, versions, votes with members, hearings and bill text.

Anonymous use is limited to 30 requests a minute, which the state's
SCRAPELIB_RPM (12) stays under.

A challenge or an HTML page where JSON was asked for raises, never yields an
empty list: an empty scrape is indistinguishable from a quiet session, which
is the failure LawSignals keeps paying for ("a state invisible to a candidate
query is silent, not failing").
"""

import re

import scrapelib

API_ROOT = "https://www.kslegislature.gov/api/v1/"
SITE_ROOT = "https://www.kslegislature.gov"

# The list endpoints cap a page at 200 rows whatever limit is asked for.
PAGE_SIZE = 200


class KansasApiError(Exception):
    pass


class UnknownBiennium(KansasApiError):
    """The API does not list the biennium yet (LawSignals ETL-55).

    By 2026-12-14 a biennium with no measures answers HTTP 400
    {"detail": "Unknown biennium 'b2027_28'. ..."} where it used to answer an
    empty list. Only that exact answer counts as empty; any other 400 raises.
    """


def api_get(scraper, url, params=None):
    try:
        response = scraper.get(
            url, params=params, headers={"Accept": "application/json"}
        )
    except scrapelib.HTTPError as error:
        response = error.response
        if response.status_code == 400:
            try:
                detail = str(response.json().get("detail", ""))
            except ValueError:
                detail = ""
            if detail.startswith("Unknown biennium"):
                raise UnknownBiennium(detail) from error
        raise
    content_type = response.headers.get("Content-Type", "")
    if response.headers.get("cf-mitigated") or "json" not in content_type:
        raise KansasApiError(
            f"{url} answered HTTP {response.status_code} {content_type!r}"
            f" cf-mitigated={response.headers.get('cf-mitigated')!r}, not JSON"
        )
    return response.json()


def api_list(scraper, path, **params):
    """Yield every row of a paginated list endpoint.

    Two pagination shapes exist: DRF `next` URLs (bill_status, votes) and
    `next_offset` (hearings).
    """
    params.setdefault("limit", PAGE_SIZE)
    url = API_ROOT + path
    try:
        data = api_get(scraper, url, params)
    except UnknownBiennium as error:
        # Nothing to yield; each caller raises EmptyScrape on a zero count.
        scraper.warning(f"{url}: {error}")
        return
    while True:
        results = data.get("results")
        if not isinstance(results, list):
            raise KansasApiError(f"{url}: no results list in {sorted(data)}")
        yield from results
        if data.get("next"):
            data = api_get(scraper, data["next"])
        elif data.get("next_offset") not in (None, ""):
            params["offset"] = data["next_offset"]
            data = api_get(scraper, url, params)
        else:
            return


def display_bill_id(bill_no):
    """HB2401 -> HB 2401, the identifier form already stored for Kansas."""
    match = re.match(r"^([A-Z]+)\s*(\d+)$", bill_no.strip().upper())
    if not match:
        return bill_no.strip()
    return f"{match.group(1)} {match.group(2)}"
