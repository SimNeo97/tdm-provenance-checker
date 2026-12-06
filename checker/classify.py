"""Turn the findings of the three checks into one of three levels.

This is the only file that draws a conclusion. The checks report what they
found; the decision rules are all here, so they can be read and tested in
one place.

The best possible result is "no obstacle detected". The tool never says
"permitted".
"""

from dataclasses import dataclass, field

from checker.licences import LicenceFinding
from checker.manifest import DataSource
from checker.robots import RobotsFinding
from checker.tdmrep import TdmrepFinding

NO_OBSTACLE = "No obstacle detected"
CONDITIONAL = "Conditional use"
OBSTACLE = "Obstacle detected or incomplete documentation"

# Higher number = more serious. The final level is the most serious one found.
_SEVERITY = {NO_OBSTACLE: 0, CONDITIONAL: 1, OBSTACLE: 2}

FLAG_LICENCE_AND_RESERVATION = "Licence and reservation together"


@dataclass
class Assessment:
    """The conclusion for one source."""

    level: str = NO_OBSTACLE
    reasons: list[str] = field(default_factory=list)
    flags: list[str] = field(default_factory=list)

    def add(self, level: str, reason: str) -> None:
        """Record a reason and raise the level if this one is more serious."""
        self.reasons.append(reason)
        if _SEVERITY[level] > _SEVERITY[self.level]:
            self.level = level


def classify(
    source: DataSource,
    licence: LicenceFinding,
    robots: RobotsFinding,
    tdmrep: TdmrepFinding,
) -> Assessment:
    """Apply the decision rules to the findings for one source."""
    result = Assessment()
    info = licence.licence_info
    licence_permits = bool(info and info.permits_reproduction)

    # ---- 1. Licence -------------------------------------------------------
    if licence.status_licence == "missing":
        result.add(OBSTACLE, "No licence is declared (incomplete documentation).")
    elif licence.status_licence == "unrecognised":
        result.add(
            OBSTACLE,
            f"The declared licence '{licence.declared_licence}' is not recognised "
            "(incomplete documentation).",
        )
    elif not licence_permits:
        result.add(
            OBSTACLE,
            f"Declared licence: {info.label}. It grants no permission to reproduce.",
        )
    else:
        if info.attribution_required:
            result.add(
                CONDITIONAL,
                f"{info.label} requires attribution; how this is met at the scale "
                "of a training dataset needs human assessment.",
            )
        if not info.commercial_use:
            result.add(
                CONDITIONAL,
                f"{info.label} excludes commercial use; whether training a model "
                "is 'commercial' needs human assessment.",
            )
        if not info.derivatives:
            result.add(
                CONDITIONAL,
                f"{info.label} excludes derivatives; whether a model or its output "
                "is a derivative needs human assessment.",
            )
        if info.share_alike:
            result.add(
                CONDITIONAL,
                f"{info.label} requires share-alike for adapted material.",
            )
        if not result.reasons:
            result.reasons.append(
                f"Declared licence: {info.label}. No licence conditions found."
            )

    # ---- 2. Machine-readable reservation ---------------------------------
    reservation_signals = []

    if robots.status == "checked" and robots.disallowed:
        crawlers = ", ".join(robots.disallowed)
        if robots.all_crawlers_disallowed:
            reservation_signals.append(
                "robots.txt disallows all crawlers for this address, "
                f"including the AI crawlers checked ({crawlers})."
            )
        else:
            reservation_signals.append(
                f"robots.txt disallows these AI crawlers: {crawlers}. "
                "A robots.txt rule blocks a crawler, not a purpose."
            )

    if tdmrep.status == "reserved":
        text = f"TDMRep reservation declared ({tdmrep.channel})."
        if tdmrep.policy_url:
            text += f" Policy: {tdmrep.policy_url}"
        reservation_signals.append(text)

    if reservation_signals:
        if licence_permits:
            # The use would rely on the licence, not on the Article 4 exception.
            # Whether a site-level reservation can restrict a licence already
            # granted is a legal question, so we flag it and leave it open.
            result.flags.append(FLAG_LICENCE_AND_RESERVATION)
            for signal in reservation_signals:
                result.add(CONDITIONAL, signal)
            result.add(
                CONDITIONAL,
                "The source carries a licence that permits reproduction and also "
                "a reservation signal. The use would rely on the licence, not on "
                "the TDM exception; whether the reservation can restrict a licence "
                "already granted is left to human review.",
            )
        else:
            for signal in reservation_signals:
                result.add(OBSTACLE, signal)

    # ---- 3. Checks that could not be carried out -------------------------
    # No signal found is not the same as no reservation, so an unchecked
    # source can never be "no obstacle detected".
    if robots.status == "error":
        result.add(
            CONDITIONAL,
            f"robots.txt could not be checked ({robots.detail}); "
            "a manual check is needed.",
        )
    if tdmrep.status == "error":
        result.add(
            CONDITIONAL,
            "TDMRep could not be checked (" + "; ".join(tdmrep.unchecked) + "); "
            "a manual check is needed.",
        )
    elif tdmrep.unchecked:
        result.add(
            CONDITIONAL,
            "TDMRep was only partly checked; not checked: "
            + "; ".join(tdmrep.unchecked) + ".",
        )

    # ---- 4. Provenance ----------------------------------------------------
    # A rightsholder is not expected for public-domain or CC0 material.
    needs_rightsholder = not (info and info.licence_id in ("PUBLIC-DOMAIN", "CC0"))
    if needs_rightsholder and not source.rightsholder:
        result.add(
            CONDITIONAL, "No rightsholder is declared (provenance incomplete)."
        )

    return result