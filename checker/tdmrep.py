"""TDMRep check: does the site declare a TDM reservation?

The W3C TDM Reservation Protocol lets a rightsholder declare a reservation
in three places. We look at all three:

    1. the file /.well-known/tdmrep.json
    2. the HTTP header  tdm-reservation
    3. the HTML tag     <meta name="tdm-reservation" content="1">

The value 1 means "TDM rights are reserved", 0 means "not reserved".
"""

import logging
import re
from dataclasses import dataclass, field
from html.parser import HTMLParser
from urllib.parse import urlsplit

import requests

from checker.robots import TIMEOUT_SECONDS, USER_AGENT

logger = logging.getLogger(__name__)

MAX_HTML_CHARACTERS = 200_000  # the meta tags are in <head>, near the top


@dataclass
class TdmrepFinding:
    """Result of the TDMRep check for one source.

    status is one of:
        "reserved"     - a reservation was declared (value 1)
        "not_reserved" - the site explicitly declares no reservation (value 0)
        "no_signal"    - no TDMRep declaration was found
        "error"        - none of the three places could be checked
    """

    status: str
    channel: str = ""
    policy_url: str = ""
    unchecked: list[str] = field(default_factory=list)


# ---------------------------------------------------------------- pure helpers
# These functions do not touch the network, so they can be tested directly.


def location_matches(pattern: str, path: str) -> bool:
    """Does a `location` pattern from tdmrep.json cover this path?

    Patterns work like robots.txt paths: they match from the start of the
    path, `*` stands for any characters and `$` marks the end.
    """
    regex = re.escape(pattern).replace(r"\*", ".*")
    if regex.endswith(r"\$"):
        regex = regex[:-2] + "$"
    return re.match(regex, path) is not None


def reservation_from_rules(rules: object, path: str) -> tuple[str, str] | None:
    """Find the first rule in tdmrep.json that covers the path.

    Returns:
        (reservation value as text, policy url) or None if no rule applies.
    """
    if not isinstance(rules, list):
        return None

    for rule in rules:
        if not isinstance(rule, dict):
            continue
        location = str(rule.get("location", ""))
        if location and location_matches(location, path):
            value = str(rule.get("tdm-reservation", "")).strip()
            policy = str(rule.get("tdm-policy", "") or "").strip()
            return value, policy
    return None


class _MetaTagReader(HTMLParser):
    """Collects the tdm-* meta tags of an HTML page."""

    def __init__(self) -> None:
        super().__init__()
        self.values: dict[str, str] = {}

    def handle_starttag(self, tag, attrs):
        if tag != "meta":
            return
        attributes = {key.lower(): (value or "") for key, value in attrs}
        name = attributes.get("name", "").lower()
        if name in ("tdm-reservation", "tdm-policy"):
            self.values[name] = attributes.get("content", "").strip()


def reservation_from_html(html: str) -> tuple[str, str] | None:
    """Read the tdm-reservation meta tag of a page, if there is one."""
    reader = _MetaTagReader()
    reader.feed(html[:MAX_HTML_CHARACTERS])
    if "tdm-reservation" not in reader.values:
        return None
    return reader.values["tdm-reservation"], reader.values.get("tdm-policy", "")


def _finding(value: str, policy: str, channel: str) -> TdmrepFinding | None:
    """Turn a declared value into a finding. Unknown values give None."""
    if value == "1":
        return TdmrepFinding(status="reserved", channel=channel, policy_url=policy)
    if value == "0":
        return TdmrepFinding(status="not_reserved", channel=channel)
    return None


# -------------------------------------------------------------- network check


def check_tdmrep(url: str) -> TdmrepFinding:
    """Look for a TDMRep declaration in the three places."""
    parts = urlsplit(url)
    path = parts.path or "/"
    well_known_url = f"{parts.scheme}://{parts.netloc}/.well-known/tdmrep.json"
    headers = {"User-Agent": USER_AGENT}
    unchecked: list[str] = []
    explicit_zero: TdmrepFinding | None = None

    # 1. /.well-known/tdmrep.json
    logger.info("Checking TDMRep file: %s", well_known_url)
    try:
        response = requests.get(well_known_url, headers=headers, timeout=TIMEOUT_SECONDS)
        if response.status_code == 200:
            try:
                match = reservation_from_rules(response.json(), path)
            except ValueError:
                # Many sites answer 200 with an HTML page for any address.
                match = None
            if match:
                finding = _finding(match[0], match[1], "tdmrep.json")
                if finding and finding.status == "reserved":
                    return finding
                explicit_zero = explicit_zero or finding
        elif response.status_code not in (404, 410):
            unchecked.append(f"tdmrep.json (HTTP {response.status_code})")
    except requests.RequestException as error:
        logger.error("tdmrep.json could not be fetched: %s", error)
        unchecked.append(f"tdmrep.json ({type(error).__name__})")

    # 2 and 3. One request for the page gives both its headers and its HTML.
    logger.info("Checking TDMRep header and meta tag: %s", url)
    try:
        response = requests.get(url, headers=headers, timeout=TIMEOUT_SECONDS)
        if response.status_code == 200:
            header_value = response.headers.get("tdm-reservation", "").strip()
            if header_value:
                finding = _finding(
                    header_value, response.headers.get("tdm-policy", ""), "HTTP header"
                )
                if finding and finding.status == "reserved":
                    return finding
                explicit_zero = explicit_zero or finding

            if "html" in response.headers.get("Content-Type", "").lower():
                match = reservation_from_html(response.text)
                if match:
                    finding = _finding(match[0], match[1], "HTML meta tag")
                    if finding and finding.status == "reserved":
                        return finding
                    explicit_zero = explicit_zero or finding
        else:
            unchecked.append(f"page header and meta tag (HTTP {response.status_code})")
    except requests.RequestException as error:
        logger.error("Page could not be fetched: %s", error)
        unchecked.append(f"page header and meta tag ({type(error).__name__})")

    if explicit_zero:
        explicit_zero.unchecked = unchecked
        return explicit_zero

    if len(unchecked) == 2:
        return TdmrepFinding(status="error", unchecked=unchecked)

    return TdmrepFinding(status="no_signal", unchecked=unchecked)