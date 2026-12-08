"""Run the checker from the terminal:  python main.py [path/to/manifest.csv]"""

import logging
import sys
from datetime import datetime
from pathlib import Path

from checker.logging_setup import set_up_logging
from checker.manifest import load_manifest
from checker.pipeline import assess_all
from checker.report import render_markdown


def main() -> None:
    log_file = set_up_logging()
    logger = logging.getLogger(__name__)
    logger.info("Run started, log file: %s", log_file)

    # Use the manifest given on the command line, or the default one.
    manifest_path = sys.argv[1] if len(sys.argv) > 1 else "data/manifest.csv"

    sources = load_manifest(manifest_path)
    results = assess_all(sources)
    report = render_markdown(results)

    # Save the report the same way as the logs: reports/year/month/day.
    now = datetime.now()
    report_dir = Path("reports") / now.strftime("%Y") / now.strftime("%m") / now.strftime("%d")
    report_dir.mkdir(parents=True, exist_ok=True)
    report_file = report_dir / f"report_{now.strftime('%H_%M_%S')}.md"
    report_file.write_text(report, encoding="utf-8")

    print()
    print(report)
    logger.info("Report saved to %s", report_file)


if __name__ == "__main__":
    main()