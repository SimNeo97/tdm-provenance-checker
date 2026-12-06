import logging

from checker.licences import check_declared_licence
from checker.logging_setup import set_up_logging
from checker.manifest import load_manifest

log_file = set_up_logging()
logger = logging.getLogger(__name__)
logger.info("Run started, log file: %s", log_file)

sources = load_manifest("data/manifest.csv")

for source in sources:
    finding = check_declared_licence(source.declared_licence)
    print(source.name, "->", finding.status_licence)

    info = finding.licence_info
    if info:
        print("   licence:", info.label)
        print("   reproduction:", info.permits_reproduction,
              "| commercial:", info.commercial_use,
              "| derivatives:", info.derivatives,
              "| attribution:", info.attribution_required,
              "| share-alike:", info.share_alike)