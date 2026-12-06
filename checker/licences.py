"""Licence check: recognise the declared licence of a source and record what it allows.

This check does not need network access, so it can run in an offline environment.
It only interprets the text that the person who wrote the manifest declared;
it does not verify that the declaration is true.
"""

import logging
import re
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class LicenceInfo:
    """What a licence allows."""

    licence_id: str
    label: str
    permits_reproduction: bool
    commercial_use: bool
    derivatives: bool
    attribution_required: bool
    share_alike: bool


# The licence table is data, so adding a licence means adding a row to the table.
# Keys use capital letters and hyphens, because that is the form that
# normalise_declared_licence() produces.
KNOWN_LICENCES = {
    "PUBLIC-DOMAIN": LicenceInfo(
        licence_id="PUBLIC-DOMAIN",
        label="Public Domain",
        permits_reproduction=True,
        commercial_use=True,
        derivatives=True,
        attribution_required=False,
        share_alike=False,
    ),
    "CC0": LicenceInfo(
        licence_id="CC0",
        label="CC0 (no rights reserved)",
        permits_reproduction=True,
        commercial_use=True,
        derivatives=True,
        attribution_required=False,
        share_alike=False,
    ),
    "CC-BY": LicenceInfo(
        licence_id="CC-BY",
        label="CC BY (Attribution)",
        permits_reproduction=True,
        commercial_use=True,
        derivatives=True,
        attribution_required=True,
        share_alike=False,
    ),
    "CC-BY-SA": LicenceInfo(
        licence_id="CC-BY-SA",
        label="CC BY-SA (Attribution, Share Alike)",
        permits_reproduction=True,
        commercial_use=True,
        derivatives=True,
        attribution_required=True,
        share_alike=True,
    ),
    "CC-BY-ND": LicenceInfo(
        licence_id="CC-BY-ND",
        label="CC BY-ND (Attribution, No Derivatives)",
        permits_reproduction=True,
        commercial_use=True,
        derivatives=False,
        attribution_required=True,
        share_alike=False,
    ),
    "CC-BY-NC": LicenceInfo(
        licence_id="CC-BY-NC",
        label="CC BY-NC (Attribution, Non-Commercial)",
        permits_reproduction=True,
        commercial_use=False,
        derivatives=True,
        attribution_required=True,
        share_alike=False,
    ),
    "CC-BY-NC-SA": LicenceInfo(
        licence_id="CC-BY-NC-SA",
        label="CC BY-NC-SA (Attribution, Non-Commercial, Share Alike)",
        permits_reproduction=True,
        commercial_use=False,
        derivatives=True,
        attribution_required=True,
        share_alike=True,
    ),
    "CC-BY-NC-ND": LicenceInfo(
        licence_id="CC-BY-NC-ND",
        label="CC BY-NC-ND (Attribution, Non-Commercial, No Derivatives)",
        permits_reproduction=True,
        commercial_use=False,
        derivatives=False,
        attribution_required=True,
        share_alike=False,
    ),
    "ALL-RIGHTS-RESERVED": LicenceInfo(
        licence_id="ALL-RIGHTS-RESERVED",
        label="All Rights Reserved",
        permits_reproduction=False,
        commercial_use=False,
        derivatives=False,
        attribution_required=False,
        share_alike=False,
    ),
}

# Other ways people write the same thing.
ALIASES_KNOWN_LICENCES = {
    "PD": "PUBLIC-DOMAIN",
    "PUBLICDOMAIN": "PUBLIC-DOMAIN",
    "CC-ZERO": "CC0",
    "COPYRIGHT": "ALL-RIGHTS-RESERVED",
    "PROPRIETARY": "ALL-RIGHTS-RESERVED",
    "ΜΕ-ΕΠΙΦΥΛΑΞΗ-ΠΑΝΤΟΣ-ΔΙΚΑΙΩΜΑΤΟΣ": "ALL-RIGHTS-RESERVED",
}


@dataclass(frozen=True)
class LicenceFinding:
    """Result of the licence check for one source.

    status_licence is one of:
        "recognised"   - the licence is in the table, see `licence_info`
        "unrecognised" - something was declared but it is not in the table
        "missing"      - nothing was declared
    """

    declared_licence: str
    status_licence: str
    licence_info: LicenceInfo | None = None


def normalise_declared_licence(declared_licence: str) -> str:
    """Bring a declared licence to the form used as key in the table.

    Examples: "cc by 4.0" -> "CC-BY", "CC_BY-SA-3.0" -> "CC-BY-SA".
    """
    text = declared_licence.strip().upper()
    text = re.sub(r"[\s_]+", "-", text)             # spaces/underscores -> hyphen
    text = re.sub(r"-\d+(\.\d+)*$", "", text)       # drop a version at the end
    text = text.strip("-")
    return ALIASES_KNOWN_LICENCES.get(text, text)


def check_declared_licence(declared_licence: str) -> LicenceFinding:
    """Recognise the declared licence."""
    if not declared_licence.strip():
        return LicenceFinding(declared_licence="", status_licence="missing")

    key = normalise_declared_licence(declared_licence)
    info = KNOWN_LICENCES.get(key)

    if info is None:
        logger.warning("Unrecognised licence: %r", declared_licence)
        return LicenceFinding(
            declared_licence=declared_licence, status_licence="unrecognised"
        )

    return LicenceFinding(
        declared_licence=declared_licence,
        status_licence="recognised",
        licence_info=info,
    )