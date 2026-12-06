"""robots.txt check: are known AI crawlers disallowed for this source?

Important limit: a robots.txt rule blocks a *crawler*, not a *purpose*.
The finding therefore says "crawler X is disallowed" and never
"training is prohibited".
"""

import logging
from dataclasses import dataclass, field
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser

import requests

logger = logging.getLogger(__name__)

# Crawlers whose operators say they collect data for AI model training.
AI_CRAWLERS = (
    "GPTBot",
    "ClaudeBot",
    "CCBot",
    "Google-Extended",
    "Applebot-Extended",
    "Bytespider",
    "Meta-ExternalAgent",
)

# A name no site has rules for. If even this one is disallowed, the rule
# applies to every crawler and is not specific to AI.
GENERIC_AGENT = "tdm-provenance-checker-generic-agent"

USER_AGENT = (
    "tdm-provenance-checker/0.1 "
    "(+https://github.com/SimNeo97/tdm-provenance-checker)"
)
TIMEOUT_SECONDS = 10


@dataclass
class RobotsFinding:
    """Result of the robots.txt check for one source.

    status is one of:
        "checked"   - robots.txt was read, see `disallowed`
        "not_found" - the site has no robots.txt
        "error"     - robots.txt could not be checked
    """

    status: str
    robots_url: str = ""
    disallowed: list[str] = field(default_factory=list)
    all_crawlers_disallowed: bool = False
    detail: str = ""


def robots_url_for(url: str) -> str:
    """https://site.org/some/page -> https://site.org/robots.txt"""
    parts = urlsplit(url)
    return f"{parts.scheme}://{parts.netloc}/robots.txt"


def evaluate_robots(robots_text: str, url: str) -> tuple[list[str], bool]:
    """Decide, from the text of a robots.txt, which AI crawlers are disallowed.

    This function does not touch the network, so it can be tested with
    saved text.

    Returns:
        (list of disallowed AI crawlers, whether every crawler is disallowed)
    """
    parser = RobotFileParser()
    parser.parse(robots_text.splitlines())

    disallowed = [
        crawler for crawler in AI_CRAWLERS if not parser.can_fetch(crawler, url)
    ]
    all_crawlers_disallowed = not parser.can_fetch(GENERIC_AGENT, url)
    return disallowed, all_crawlers_disallowed


def check_robots(url: str) -> RobotsFinding:
    """Download the site's robots.txt and check the AI crawlers."""
    robots_url = robots_url_for(url)
    logger.info("Checking robots.txt: %s", robots_url)

    try:
        response = requests.get(
            robots_url, headers={"User-Agent": USER_AGENT}, timeout=TIMEOUT_SECONDS
        )
    except requests.RequestException as error:
        logger.error("robots.txt could not be fetched: %s", error)
        return RobotsFinding(
            status="error", robots_url=robots_url, detail=type(error).__name__
        )

    if response.status_code in (404, 410):
        return RobotsFinding(status="not_found", robots_url=robots_url)

    if response.status_code != 200:
        # e.g. 403: the site refused our request. We cannot tell what the
        # file says, so we report that instead of assuming "no rules".
        logger.warning("robots.txt returned HTTP %d", response.status_code)
        return RobotsFinding(
            status="error",
            robots_url=robots_url,
            detail=f"HTTP {response.status_code}",
        )

    disallowed, all_crawlers_disallowed = evaluate_robots(response.text, url)
    return RobotsFinding(
        status="checked",
        robots_url=robots_url,
        disallowed=disallowed,
        all_crawlers_disallowed=all_crawlers_disallowed,
    )