import logging

from checker.logging_setup import set_up_logging

log_file = set_up_logging()
logger = logging.getLogger(__name__)

logger.info("Run started, log file: %s", log_file)