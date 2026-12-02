import re

# LawSignals ETL-42. Since about 2026-11-28 www.wvlegislature.gov drops TCP
# connections on port 80 (connect timeout every time from the production box,
# 2026-12-02), while https answers 200 in about 0.1 s. The events scraper still
# asked for http:// committee pages, waited out every retry, and the run ended
# after the bills were saved. Any http:// URL for the legislature's hosts,
# whether written here or read from a page, is sent as https.
_HTTP_WV = re.compile(
    r"^http://((?:www\.)?(?:wvlegislature\.gov|legis\.state\.wv\.us))",
    re.IGNORECASE,
)


def to_https(url):
    if isinstance(url, bytes):
        url = url.decode()
    return _HTTP_WV.sub(r"https://\1", url)


class HttpsOnlyMixin:
    def request(self, method, url, *args, **kwargs):
        return super().request(method, to_https(url), *args, **kwargs)
