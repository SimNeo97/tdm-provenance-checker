import logging 
from datetime import datetime
from pathlib import Path

def set_up_logging(
    log_dir: Path = Path("logs"),
    log_file_name: str | None = None,
    log_level: int = logging.INFO,
) -> Path:
    """
    Set up logging configuration.

    Args:
        log_dir (Path): Base directory for logs. Default is "logs".
        log_file_name (str | None): Name of the log file.
            If None, it is built from the current time.
        log_level (int): Logging level. Default is logging.INFO.

    Returns:
        Path: The path of the log file for this run.
    """
    now = datetime.now()

    # Folder for today, e.g. logs/2026-12-03
    day_dir = log_dir / now.strftime("%Y") / now.strftime("%m") / now.strftime("%d")
    day_dir.mkdir(parents=True, exist_ok=True)

    # File name is computed here, at call time
    if log_file_name is None:
        log_file_name = f"log_{now.strftime('%H_%M_%S')}.log"

    log_file = day_dir / log_file_name

    logging.basicConfig(
        level=log_level,
        format="%(asctime)s - %(levelname)s - %(name)s - %(message)s",
        handlers=[
            logging.FileHandler(log_file, encoding="utf-8"),
            logging.StreamHandler(),
        ],
    )

    return log_file