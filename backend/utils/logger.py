import json
import logging
import sys
from typing import Any

logger = logging.getLogger("ayaka_sync_api")
if not logger.handlers:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
    logger.addHandler(handler)
logger.setLevel(logging.INFO)


def safe_json(value: Any) -> Any:
    try:
        json.dumps(value)
        return value
    except (TypeError, ValueError):
        return str(value)


def log_event(message: str, **fields: Any) -> None:
    logger.info(message, extra={"fields": safe_json(fields)})
