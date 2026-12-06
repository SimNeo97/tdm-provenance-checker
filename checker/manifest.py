"""Read the manifest.csv: the list of data sources the tool will check"""

import csv
import logging
from dataclasses import dataclass
from typing import TextIO

logger = logging.getLogger(__name__)
REQUIRED_COLUMNS = ["name", "url", "declared_licence"]

@dataclass(frozen = True)
class DataSource:
    name: str
    url: str
    declared_licence: str
    rightsholder: str = ""
    licence_url: str = ""

def parse_manifest(file: TextIO) -> list[DataSource]:
    """
    Read sources from an open CSV file.

    Raises:
        ValueError: if a required column is missing.
    """
    reader = csv.DictReader(file)

    columns = reader.fieldnames or []
    missing = [column for column in REQUIRED_COLUMNS if column not in columns]
    if missing:
        raise ValueError(
            "The manifest is missing required column(s): " + ", ".join(missing)
        )

    sources = []
    for line_number, row in enumerate(reader, start=2):
        name = (row.get("name") or "").strip()
        url = (row.get("url") or "").strip()

        # A row without a URL cannot be checked at all, so we skip it.
        if not url:
            logger.warning("Line %d skipped: no URL given", line_number)
            continue

        sources.append(
            DataSource(
                name=name or url,
                url=url,
                declared_licence=(row.get("declared_licence") or "").strip(),
                rightsholder=(row.get("rightsholder") or "").strip(),
                licence_url=(row.get("licence_url") or "").strip(),
            )
        )

    logger.info("Loaded %d source(s) from the manifest", len(sources))
    return sources


def load_manifest(path: str) -> list[DataSource]:
    """Read sources from a CSV file on disk."""
    # utf-8-sig also accepts files saved by Excel, which start with a hidden mark.
    with open(path, newline="", encoding="utf-8-sig") as file:
        return parse_manifest(file)
