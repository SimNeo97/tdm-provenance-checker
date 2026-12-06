"""Run all checks for a source. Used by both main.py and app.py."""

import logging
from dataclasses import dataclass

from checker.classify import Assessment, classify
from checker.licences import LicenceFinding, check_declared_licence
from checker.manifest import DataSource
from checker.robots import RobotsFinding, check_robots
from checker.tdmrep import TdmrepFinding, check_tdmrep

logger = logging.getLogger(__name__)


@dataclass
class SourceResult:
    """Everything the tool found and concluded about one source."""

    source: DataSource
    licence: LicenceFinding
    robots: RobotsFinding
    tdmrep: TdmrepFinding
    assessment: Assessment


def assess_source(source: DataSource) -> SourceResult:
    """Run the three checks for one source and classify the findings."""
    logger.info("Assessing source: %s (%s)", source.name, source.url)

    licence = check_declared_licence(source.declared_licence)
    robots = check_robots(source.url)
    tdmrep = check_tdmrep(source.url)
    assessment = classify(source, licence, robots, tdmrep)

    logger.info("Result for %s: %s", source.name, assessment.level)
    return SourceResult(source, licence, robots, tdmrep, assessment)


def assess_all(sources: list[DataSource]) -> list[SourceResult]:
    """Assess every source of a manifest, in order."""
    return [assess_source(source) for source in sources]