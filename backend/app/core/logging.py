"""Consistent structured and plain-text logging setup."""

from __future__ import annotations

import json
import logging
import sys
from datetime import datetime, timezone
from typing import Any


class JsonLogFormatter(logging.Formatter):
    """Lightweight JSON formatter requiring no external dependencies."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        request_id = getattr(record, "request_id", None)
        if request_id:
            payload["request_id"] = request_id
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=True)


class TextLogFormatter(logging.Formatter):
    """Readable plain-text formatter for local development."""

    def __init__(self) -> None:
        super().__init__(
            fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
            datefmt="%Y-%m-%dT%H:%M:%S%z",
        )


def configure_logging(level: str = "INFO", log_format: str = "text") -> logging.Logger:
    """Configure application logging cleanly without duplicating handlers."""
    logger = logging.getLogger("knowverse")
    logger.setLevel(getattr(logging, level.upper(), logging.INFO))
    logger.propagate = False

    formatter: logging.Formatter = (
        JsonLogFormatter() if log_format.lower() == "json" else TextLogFormatter()
    )

    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    else:
        for handler in logger.handlers:
            handler.setFormatter(formatter)

    return logger


def get_logger(name: str = "knowverse") -> logging.Logger:
    """Return a namespaced logger under the `knowverse` root logger."""
    if name == "knowverse" or name.startswith("knowverse."):
        return logging.getLogger(name)
    return logging.getLogger(f"knowverse.{name}")
