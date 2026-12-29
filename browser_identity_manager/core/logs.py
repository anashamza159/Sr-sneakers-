"""Structured (JSON lines) logging with redaction of sensitive fields."""

from __future__ import annotations

import json
import logging
import re
from datetime import datetime, timezone
from logging.handlers import RotatingFileHandler
from pathlib import Path
from urllib.parse import urlsplit

LOGGER_NAME = "identity_manager"
_log = logging.getLogger(LOGGER_NAME)

_SENSITIVE = re.compile(
    r"pass(word|wd)?|token|secret|authori[sz]ation|cookie_?(value|content)|session_?storage", re.I
)
_URL = re.compile(r"\b(?:https?|wss?)://[^\s\"'<>]+", re.I)


def _strip_url(match: re.Match) -> str:
    """Keep scheme and host only: paths and queries can carry tokens."""
    try:
        parts = urlsplit(match.group(0))
        port = f":{parts.port}" if parts.port else ""
        return f"{parts.scheme}://{parts.hostname}{port}"
    except ValueError:
        return "[url]"


def redact(value, key: str = ""):
    if key and _SENSITIVE.search(key):
        return "[redacted]"
    if isinstance(value, dict):
        return {str(k): redact(v, str(k)) for k, v in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [redact(v) for v in value]
    if isinstance(value, str):
        return _URL.sub(_strip_url, value)
    return value


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        entry = {
            "time": datetime.fromtimestamp(record.created, timezone.utc).isoformat(timespec="milliseconds"),
            "level": record.levelname,
            "event": redact(record.getMessage()),
        }
        entry.update(redact(getattr(record, "fields", {})))
        if record.exc_info:
            entry["traceback"] = redact(self.formatException(record.exc_info))
        return json.dumps(entry, ensure_ascii=False, default=str)


class ConsoleFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        fields = redact(getattr(record, "fields", {}))
        detail = " ".join(f"{k}={v}" for k, v in fields.items())
        return f"[{record.levelname}] {redact(record.getMessage())} {detail}".rstrip()


def setup_logging(log_dir: Path, verbose: bool = False) -> None:
    close_logging()
    log_dir.mkdir(parents=True, exist_ok=True)
    _log.setLevel(logging.INFO)
    _log.propagate = False
    file_handler = RotatingFileHandler(
        log_dir / "app.log", maxBytes=1_000_000, backupCount=5, encoding="utf-8", delay=True
    )
    file_handler.setFormatter(JsonFormatter())
    console = logging.StreamHandler()
    console.setLevel(logging.INFO if verbose else logging.WARNING)
    console.setFormatter(ConsoleFormatter())
    _log.addHandler(file_handler)
    _log.addHandler(console)


def close_logging() -> None:
    for handler in list(_log.handlers):
        _log.removeHandler(handler)
        handler.close()


def log_event(event: str, level: int = logging.INFO, exc_info=None, **fields) -> None:
    _log.log(level, event, extra={"fields": fields}, exc_info=exc_info)
