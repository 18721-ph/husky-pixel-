"""Small app-local lifecycle log. Never logs input coordinates or other app activity."""
import logging
from logging.handlers import RotatingFileHandler


def lifecycle_logger(settings_path):
    logger = logging.getLogger(f"husky.lifecycle.{settings_path}")
    if not logger.handlers:
        try:
            settings_path.parent.mkdir(parents=True, exist_ok=True)
            handler = RotatingFileHandler(settings_path.parent / "lifecycle.log", maxBytes=131072, backupCount=1, encoding="utf-8")
            handler.setFormatter(logging.Formatter("%(asctime)s %(message)s"))
        except OSError:
            handler = logging.NullHandler()
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        logger.propagate = False
    return logger
