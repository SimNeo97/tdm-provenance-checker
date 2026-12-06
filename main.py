import logging

from checker.logging_setup import set_up_logging
from checker.manifest import load_manifest
from checker.pipeline import assess_all

log_file = set_up_logging()
logger = logging.getLogger(__name__)
logger.info("Run started, log file: %s", log_file)

sources = load_manifest("data/manifest.csv")
results = assess_all(sources)

print()
for result in results:
    print(result.source.name)
    print("   LEVEL:", result.assessment.level)
    for flag in result.assessment.flags:
        print("   FLAG:", flag)
    for reason in result.assessment.reasons:
        print("   -", reason)
    print()